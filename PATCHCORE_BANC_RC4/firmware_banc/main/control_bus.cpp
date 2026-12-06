#include "control_bus.h"
#include "config.h"
#include "bench_profile.h"
#include "parameters.h"
#include "shift_bus.h"
#include "analog.h"
#include "cvio.h"
#include "looper_link.h"
#include "audio.h"
#include "sequencer.h"
#include "switches.h"
#include <cmath>
#include <cstddef>
#include <array>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace {
const char* TAG = "controls";
spi_device_handle_t adc = nullptr;
std::array<std::array<float, hw::kControlsPerTranche>, hw::kNumTranches> filtered{};

using synth::Param;

// V4.4.2 : les 16 canaux MUX sont disponibles pour les commandes ; les jacks
// de patch sont lus sur leur chaîne 74HCS165 dédiée.
constexpr Param map[hw::kNumTranches][hw::kControlsPerTranche] = {
 {Param::Vco1Tune,Param::Vco1Fine,Param::Vco1Wave,Param::Vco1Pwm,Param::Vco1Fm,Param::Vco1Sync,Param::Vco1Glide,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::Vco2Tune,Param::Vco2Fine,Param::Vco2Wave,Param::Vco2Pwm,Param::Vco2Fm,Param::Vco2Ring,Param::Vco2Detune,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::Cutoff,Param::Resonance,Param::FilterEnvAmount,Param::Drive,Param::Keytrack,Param::FilterMorph,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::VcfA,Param::VcfD,Param::VcfS,Param::VcfR,Param::VcaA,Param::VcaD,Param::VcaS,Param::VcaR,Param::VelToVcf,Param::VelToVca,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::Lfo1Rate,Param::Lfo1ToPitch,Param::Lfo1ToFilter,Param::Lfo2Rate,Param::Lfo2ToPitch,Param::Lfo2ToFilter,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::MixVco1Level,Param::MixVco2Level,Param::NoiseLevel,Param::ExtLevel,Param::Master,Param::ChorusAmount,Param::DelayMix,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::VcaGain,Param::VcaCvAmount,Param::VcaOffset,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::SeqStep1,Param::SeqStep2,Param::SeqStep3,Param::SeqStep4,Param::SeqStep5,Param::SeqStep6,Param::SeqStep7,Param::SeqStep8,Param::Tempo,Param::Swing,Param::GateLength,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::SeqStep9,Param::SeqStep10,Param::SeqStep11,Param::SeqStep12,Param::SeqStep13,Param::SeqStep14,Param::SeqStep15,Param::SeqStep16,Param::SeqLength,Param::SeqDirection,Param::SeqSlide,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::DelayTime,Param::DelayFeedback,Param::ChorusRate,Param::ChorusDepth,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::RndRate,Param::RndRange,Param::RndSlew,Param::RndProbability,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::DrumKickTune,Param::DrumKickDecay,Param::DrumKickDrive,Param::DrumSnareTune,Param::DrumSnareSnap,Param::DrumSnareDecay,Param::DrumHatTone,Param::DrumHatClosed,Param::DrumHatOpen,Param::DrumPercTone,Param::DrumPercDecay,Param::DrumPercType,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::EucKickLength,Param::EucKickFill,Param::EucKickRotate,Param::EucSnareLength,Param::EucSnareFill,Param::EucSnareRotate,Param::EucHatLength,Param::EucHatFill,Param::EucHatRotate,Param::EucPercLength,Param::EucPercFill,Param::EucPercRotate,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::LoopLevel1,Param::LoopLevel2,Param::LoopLevel3,Param::LoopLevel4,Param::LoopLength,Param::LoopInput,Param::LoopFade,Param::LoopSpeed,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::CvOutOffsetA,Param::CvOutOffsetB,Param::CvOutOffsetC,Param::CvOutOffsetD,Param::CvInGainA,Param::CvInGainB,Param::CvInGainC,Param::CvInGainD,Param::CvInRawA,Param::CvInRawB,Param::CvInRawC,Param::CvInRawD,Param::Count,Param::Count,Param::Count,Param::Count},
 {Param::UtilAttenA,Param::UtilAttenB,Param::UtilOffset,Param::UtilCvMix,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count,Param::Count}
};

void mux(uint8_t c) {
  gpio_set_level(hw::MUX_S0, c & 1);
  gpio_set_level(hw::MUX_S1, (c >> 1) & 1);
  gpio_set_level(hw::MUX_S2, (c >> 2) & 1);
  gpio_set_level(hw::MUX_S3, (c >> 3) & 1);
}

uint16_t read_adc(uint8_t channel) {
  const uint8_t cmd = 0x06 | ((channel >> 2) & 0x01);
  uint8_t txb[3] = {cmd, uint8_t((channel & 0x03) << 6), 0};
  spi_transaction_t tr{};
  tr.length = 24; tr.flags=SPI_TRANS_USE_TXDATA | SPI_TRANS_USE_RXDATA;
  for(int i=0;i<3;++i) tr.tx_data[i]=txb[i];
  ESP_ERROR_CHECK(spi_device_polling_transmit(adc, &tr));
  return uint16_t(((tr.rx_data[1] & 0x0f) << 8) | tr.rx_data[2]);
}

constexpr uint8_t kAdcChannel = 0;

void sample_control(int tranche, int channel, float alpha) {
  mux(uint8_t(channel));
  esp_rom_delay_us(12);
  const float raw = read_adc(kAdcChannel) / 4095.f;
  float& f = filtered[size_t(tranche)][size_t(channel)];
  f += alpha * (raw - f);
  const Param p = map[tranche][channel];
  if (p != Param::Count) synth::gParams.set(p, f);
}

// Les quatre vraies entrées CV sont prioritaires. À 16 tranches, un balayage
// naïf des 256 positions MUX donnait environ 80 Hz et rendait les changements
// de pitch/LFO trop crénelés. Elles sont donc lues à chaque cycle, tandis que
// la façade est répartie sur plusieurs cycles.
void scan_cvio_inputs_fast() {
  if (!bench::present(hw::kTrancheCvio)) return;
  shift_bus::select_adc(hw::kTrancheCvio);
  static bool first=true;
  for (int c = 8; c < 12; ++c) {
    const float raw = read_adc(uint8_t(c-7)) / 4095.f;
    float& v=filtered[hw::kTrancheCvio][c];
    v = first ? raw : v+.45f*(raw-v);
    synth::gParams.set(map[hw::kTrancheCvio][c],v);
  }
  first=false;
  shift_bus::select_adc(-1);
}

void scan_panel_tranche(int tranche) {
  if (!bench::present(tranche)) return;
  shift_bus::select_adc(tranche);
  for (int c = 0; c < hw::kControlsPerTranche; ++c) {
    // Les quatre CV bruts de CV I/O viennent d'être lus en priorité.
    if (tranche == hw::kTrancheCvio && c >= 8 && c < 12) continue;
    if (map[tranche][c] != Param::Count) sample_control(tranche, c, 0.25f);
  }
  shift_bus::select_adc(-1);
}

constexpr int kPanelTranchesPerCycle = 2;
void scan_controls() {
  scan_cvio_inputs_fast();
  static int next_tranche = 0;
  for (int i = 0; i < kPanelTranchesPerCycle; ++i) {
    scan_panel_tranche(bench::roles[next_tranche]);
    next_tranche = (next_tranche + 1) % 2;
  }
  shift_bus::select_adc(-1);
}

void task(void*) {
  while (true) {
    scan_controls();
    // RC1: filtre numérique exclusivement; aucun accès DAC analogique.
    float cv[4];
    audio::copy_cv_outputs(cv);
    cvio::set_outputs(cv);
    const auto snap = sequencer::snapshot();
    looper_link::Controls lc{};
    lc.levels[0] = synth::gParams.get(Param::LoopLevel1) * 1.5f;
    lc.levels[1] = synth::gParams.get(Param::LoopLevel2) * 1.5f;
    lc.levels[2] = synth::gParams.get(Param::LoopLevel3) * 1.5f;
    lc.levels[3] = synth::gParams.get(Param::LoopLevel4) * 1.5f;
    lc.input_gain = synth::gParams.get(Param::LoopInput) * 2.0f;
    lc.fade = synth::gParams.get(Param::LoopFade);
    lc.speed = 0.5f + synth::gParams.get(Param::LoopSpeed) * 1.5f;
    lc.sync = sw::closed(hw::kTrancheLoop, 4);
    lc.reverse = sw::closed(hw::kTrancheLoop, 5);
    lc.half_speed = sw::closed(hw::kTrancheLoop, 6);
    looper_link::set_controls(lc);
    const int length_index = std::clamp(int(std::lround(
        synth::gParams.get(Param::LoopLength) * 6.0f)), 0, 6);
    const int loop_steps = 1 << length_index;  // 1,2,4,...64 doubles-croches
    looper_link::set_transport(snap.bpm, loop_steps, snap.running && lc.sync);
    static bool previous_save = false;
    const bool save = sw::closed(hw::kTrancheLoop, 7);
    if (save && !previous_save) {
      int track = 0;
      for (int i = 0; i < 4; ++i) if (sw::closed(hw::kTrancheLoop, i)) { track = i; break; }
      looper_link::trigger(looper_link::Command::Save, track);
    }
    previous_save = save;
    vTaskDelay(pdMS_TO_TICKS(1));
  }
}
} // namespace

namespace controls {
void init() {
  // Valeur neutre des CV non raccordées; aucun ADC absent n'est interrogé.
  for (int c=8;c<12;++c) synth::gParams.set(map[hw::kTrancheCvio][c],.5f);
  gpio_config_t out{};
  out.mode = GPIO_MODE_OUTPUT;
  out.pin_bit_mask = (1ULL << hw::MUX_S0) | (1ULL << hw::MUX_S1) |
                     (1ULL << hw::MUX_S2) | (1ULL << hw::MUX_S3);
  ESP_ERROR_CHECK(gpio_config(&out));

  spi_bus_config_t bus{};
  bus.mosi_io_num = hw::ADC_MOSI;
  bus.miso_io_num = hw::ADC_MISO;
  bus.sclk_io_num = hw::ADC_SCLK;
  bus.quadwp_io_num = -1; bus.quadhd_io_num = -1; bus.max_transfer_sz = 8;
  ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO));

  spi_device_interface_config_t cfg{};
  cfg.clock_speed_hz = 1000000; cfg.mode = 0;
  cfg.spics_io_num = -1; cfg.queue_size = 1;
  ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &cfg, &adc));
  // RC1: module SSI2164 non monté.
  cvio::init();
  ESP_LOGI(TAG, "Bus commandes prêt : %d tranches, 16 canaux MUX entièrement disponibles",
           hw::kNumTranches);
}
void start() { xTaskCreatePinnedToCore(task, "controls", 4096, nullptr, 12, nullptr, 1); }
} // namespace controls
