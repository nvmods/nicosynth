#include "patch_matrix.h"
#include "patch_layout_rc4.h"
#include "bench_profile.h"
#include "config.h"
#include "graph_router.h"
#include "patch_types.h"
#include "shift_bus.h"
#include <array>
#include <cstddef>
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace {
const char* TAG = "patch";

struct DestinationBinding {
  patch::DestinationId destination;
  patch::AcceptedType accepted;
};

// Ordre physique des entrées 74HCS165, identique au CSV patch_destinations.csv.
constexpr DestinationBinding kBindings[] = {
  {patch::DestinationId::Vco1PitchMod,patch::AcceptedType::Modulation},
  {patch::DestinationId::Vco1PwmMod,patch::AcceptedType::Modulation},
  {patch::DestinationId::Vco1FmMod,patch::AcceptedType::AnySignal},
  {patch::DestinationId::Vco1SyncIn,patch::AcceptedType::GateOrAudio},
  {patch::DestinationId::Vco2PitchMod,patch::AcceptedType::Modulation},
  {patch::DestinationId::Vco2PwmMod,patch::AcceptedType::Modulation},
  {patch::DestinationId::Vco2FmMod,patch::AcceptedType::AnySignal},
  {patch::DestinationId::Vco2SyncIn,patch::AcceptedType::GateOrAudio},
  {patch::DestinationId::VcfAudioIn,patch::AcceptedType::Audio},
  {patch::DestinationId::VcfCutoffMod,patch::AcceptedType::Modulation},
  {patch::DestinationId::VcfResonanceMod,patch::AcceptedType::Modulation},
  {patch::DestinationId::VcfDriveMod,patch::AcceptedType::Modulation},
  {patch::DestinationId::EnvGateIn,patch::AcceptedType::Gate},
  {patch::DestinationId::EnvRetrigIn,patch::AcceptedType::Gate},
  {patch::DestinationId::EnvVelocityIn,patch::AcceptedType::Modulation},
  {patch::DestinationId::Lfo1RateMod,patch::AcceptedType::Modulation},
  {patch::DestinationId::Lfo2RateMod,patch::AcceptedType::Modulation},
  {patch::DestinationId::LfoResetIn,patch::AcceptedType::Gate},
  {patch::DestinationId::LfoClockIn,patch::AcceptedType::Gate},
  {patch::DestinationId::MixInputA,patch::AcceptedType::Audio},
  {patch::DestinationId::MixInputB,patch::AcceptedType::Audio},
  {patch::DestinationId::MixInputC,patch::AcceptedType::Audio},
  {patch::DestinationId::VcaAudioIn,patch::AcceptedType::Audio},
  {patch::DestinationId::VcaCvIn,patch::AcceptedType::Modulation},
  {patch::DestinationId::VcaGainCv,patch::AcceptedType::Modulation},
  {patch::DestinationId::SeqClockIn,patch::AcceptedType::Gate},
  {patch::DestinationId::SeqResetIn,patch::AcceptedType::Gate},
  {patch::DestinationId::SeqTransposeIn,patch::AcceptedType::Modulation},
  {patch::DestinationId::SeqLenCv,patch::AcceptedType::Modulation},
  {patch::DestinationId::SeqSlideCv,patch::AcceptedType::Modulation},
  {patch::DestinationId::SeqTranspose2In,patch::AcceptedType::Modulation},
  {patch::DestinationId::FxAudioIn,patch::AcceptedType::Audio},
  {patch::DestinationId::DelayTimeMod,patch::AcceptedType::Modulation},
  {patch::DestinationId::DelayFeedbackMod,patch::AcceptedType::Modulation},
  {patch::DestinationId::ChorusDepthMod,patch::AcceptedType::Modulation},
  {patch::DestinationId::RndTrigIn,patch::AcceptedType::Gate},
  {patch::DestinationId::RndSampleIn,patch::AcceptedType::AnySignal},
  {patch::DestinationId::RndSlewIn,patch::AcceptedType::Modulation},
  {patch::DestinationId::DrumKickTrig,patch::AcceptedType::Gate},
  {patch::DestinationId::DrumSnareTrig,patch::AcceptedType::Gate},
  {patch::DestinationId::DrumHatTrig,patch::AcceptedType::Gate},
  {patch::DestinationId::DrumPercTrig,patch::AcceptedType::Gate},
  {patch::DestinationId::EucClockIn,patch::AcceptedType::Gate},
  {patch::DestinationId::EucResetIn,patch::AcceptedType::Gate},
  {patch::DestinationId::EucFillCv,patch::AcceptedType::Modulation},
  {patch::DestinationId::LoopRecTrig,patch::AcceptedType::Gate},
  {patch::DestinationId::LoopPlayTrig,patch::AcceptedType::Gate},
  {patch::DestinationId::LoopOverdubTrig,patch::AcceptedType::Gate},
  {patch::DestinationId::LoopClearTrig,patch::AcceptedType::Gate},
  {patch::DestinationId::CvOutSrcA,patch::AcceptedType::AnySignal},
  {patch::DestinationId::CvOutSrcB,patch::AcceptedType::AnySignal},
  {patch::DestinationId::CvOutSrcC,patch::AcceptedType::AnySignal},
  {patch::DestinationId::CvOutSrcD,patch::AcceptedType::AnySignal},
  {patch::DestinationId::UtilAttenAIn,patch::AcceptedType::AnySignal},
  {patch::DestinationId::UtilAttenBIn,patch::AcceptedType::AnySignal},
  {patch::DestinationId::UtilMixAIn,patch::AcceptedType::Modulation},
  {patch::DestinationId::UtilMixBIn,patch::AcceptedType::Modulation},
};
static_assert(sizeof(kBindings) / sizeof(kBindings[0]) == hw::kPatchDestinations);

struct Observation {
  patch::SourceId source = patch::SourceId::None;
  bool conflict = false;
};

struct StableState {
  patch::SourceId candidate = patch::SourceId::None;
  patch::SourceId active = patch::SourceId::None;
  bool candidate_conflict = false;
  bool active_conflict = false;
  uint8_t count = 0;
};

std::array<StableState, hw::kPatchDestinations> states{};
constexpr uint8_t kStableFrames = 3;
// Nombre de sources balayées entre deux points de préemption. Huit sources
// représentent 2 ms d'attente active, ce qui laisse le reste du coeur 1
// respirer sans allonger notablement la trame.
constexpr int kSourcesPerSlice = 8;
constexpr int kSettleUs = 250; // 82 kΩ x (220 pF + câble), marge de relâchement

bool destination_low(const shift_bus::InputSnapshot& snap, int destination) {
  const int physical = patch_layout::dest_bits[size_t(destination)];
  const int byte = hw::kPatchInputOffset + physical / 8;
  const int bit = physical % 8;
  return ((snap[size_t(byte)] >> bit) & 1u) == 0;
}

void observe(std::array<Observation, hw::kPatchDestinations>& frame,
             int destination, patch::SourceId source) {
  auto& o = frame[size_t(destination)];
  if (o.source == patch::SourceId::None) o.source = source;
  else if (o.source != source) o.conflict = true;
}

void apply(int index, patch::SourceId source, bool conflict) {
  const auto& b = kBindings[index];
  if (conflict) {
    patch::gRouter.disconnect(b.destination);
    ESP_LOGW(TAG, "Conflit matriciel destination=%u : plusieurs sorties reliées",
             static_cast<unsigned>(b.destination));
    return;
  }
  if (source == patch::SourceId::None) {
    patch::gRouter.disconnect(b.destination);
    ESP_LOGI(TAG, "Déconnexion destination=%u", static_cast<unsigned>(b.destination));
    return;
  }
  if (!patch::is_compatible(b.accepted, patch::source_type(source))) {
    patch::gRouter.disconnect(b.destination);
    ESP_LOGW(TAG, "Patch incompatible source=%u destination=%u",
             static_cast<unsigned>(source), static_cast<unsigned>(b.destination));
    return;
  }
  patch::gRouter.connect(b.destination, source);
  ESP_LOGI(TAG, "Patch source=%u -> destination=%u",
           static_cast<unsigned>(source), static_cast<unsigned>(b.destination));
}

void commit_frame(const std::array<Observation, hw::kPatchDestinations>& frame) {
  for (int d = 0; d < hw::kPatchDestinations; ++d) {
    const auto& o = frame[size_t(d)];
    auto& s = states[size_t(d)];
    if (o.source != s.candidate || o.conflict != s.candidate_conflict) {
      s.candidate = o.source;
      s.candidate_conflict = o.conflict;
      s.count = 1;
      continue;
    }
    if (s.count < kStableFrames) ++s.count;
    if (s.count >= kStableFrames &&
        (s.active != s.candidate || s.active_conflict != s.candidate_conflict)) {
      s.active = s.candidate;
      s.active_conflict = s.candidate_conflict;
      apply(d, s.active, s.active_conflict);
    }
  }
}

void task(void*) {
  shift_bus::InputSnapshot snap{};
  std::array<Observation, hw::kPatchDestinations> frame{};
  while (true) {
    frame.fill(Observation{});

    // Amorçage : active la source 0. La capture retournée appartient à la
    // source précédente et est volontairement ignorée.
    shift_bus::patch_step(0, snap);
    esp_rom_delay_us(kSettleUs);

    for (int s = 0; s < hw::kPatchSources; ++s) {
      const int next = (s + 1 < hw::kPatchSources) ? (s + 1) : -1;
      shift_bus::patch_step(next, snap); // lit s, prépare next
      const auto source = static_cast<patch::SourceId>(s + 1);
      for (int d = 0; d < hw::kPatchDestinations; ++d)
        if (bench::present(patch_layout::source_bits[size_t(s)]/8) &&
            bench::present(patch_layout::dest_bits[size_t(d)]/8) && destination_low(snap, d)) observe(frame, d, source);
      if (next >= 0) {
        esp_rom_delay_us(kSettleUs);
        // esp_rom_delay_us() est une attente active qui ne rend jamais la main.
        // Trente-deux sources à 250 us font 8 ms d'affilée à la priorité 10 :
        // seq_ui (9), launchpad_ui (7), telemetry (7) et ui (4) tournaient à
        // moins d'un cinquième de leur cadence. On rend la main par blocs.
        if ((s % kSourcesPerSlice) == (kSourcesPerSlice - 1))
          vTaskDelay(1);
      }
    }

    commit_frame(frame);
    vTaskDelay(pdMS_TO_TICKS(2));
  }
}
} // namespace

namespace patch_matrix {
void init() {
  ESP_LOGI(TAG, "Matrice de patch prête : %d sources x %d destinations, drain ouvert",
           hw::kPatchSources, hw::kPatchDestinations);
}
void start() {
  xTaskCreatePinnedToCore(task, "patch_matrix", 4096, nullptr, 10, nullptr, 1);
}
} // namespace patch_matrix
