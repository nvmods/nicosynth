#include "sequencer.h"
#include "config.h"
#include "dsp.h"
#include "parameters.h"
#include "digital_io.h"
#include "segment_display.h"
#include "telemetry.h"
#include <cstddef>
#include <array>
#include <atomic>
#include <cmath>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace {
const char* TAG = "seq";
using synth::Param;
using sequencer::StepMode;

// --- état partagé entre la tâche audio (écriture) et l'affichage (lecture) ---
std::atomic<uint8_t> g_step{0}, g_step2{0};
std::atomic<uint32_t> g_bpm_milli{120000};
std::atomic<bool> g_running{true};
std::atomic<bool> g_para{false};
std::atomic<bool> g_reset_request{false};
std::array<std::atomic<uint8_t>, sequencer::kSteps> g_modes{};

// --- état privé à la tâche audio -------------------------------------------
float phase = 0.0f;            // 0..1 sur la durée d'un pas
int cursor = 0;                // index courant dans la longueur active
int direction = 1;             // pour le ping-pong
bool gate_open = false;
bool prev_gate = false;
dsp::GateDetect clock_in, reset_in;
dsp::Slew glide, glide2;
// Horloge externe : on mesure la période en échantillons pour reconstruire une
// phase. Sans elle, la longueur de gate n'avait aucun effet sous horloge
// externe et le gate restait ouvert en permanence.
float clock_period = 0.0f, since_edge = 0.0f;
dsp::Rng rng;
float clock_pulse = 0.0f;      // durée résiduelle de l'impulsion CLOCK OUT

constexpr Param kStepParam[sequencer::kSteps] = {
  Param::SeqStep1,  Param::SeqStep2,  Param::SeqStep3,  Param::SeqStep4,
  Param::SeqStep5,  Param::SeqStep6,  Param::SeqStep7,  Param::SeqStep8,
  Param::SeqStep9,  Param::SeqStep10, Param::SeqStep11, Param::SeqStep12,
  Param::SeqStep13, Param::SeqStep14, Param::SeqStep15, Param::SeqStep16};

int active_length() {
  const float raw = synth::gParams.get(Param::SeqLength);
  return std::clamp(int(raw * (sequencer::kSteps - 1) + 1.5f), 1, sequencer::kSteps);
}

// Le potentiomètre Dir choisit parmi quatre sens de lecture.
enum class Dir { Forward, Backward, PingPong, Random };
Dir active_direction() {
  const float d = synth::gParams.get(Param::SeqDirection);
  if (d < 0.25f) return Dir::Forward;
  if (d < 0.50f) return Dir::Backward;
  if (d < 0.75f) return Dir::PingPong;
  return Dir::Random;
}

StepMode mode_of(int index) {
  return static_cast<StepMode>(g_modes[index].load(std::memory_order_relaxed));
}

// Hauteur d'un pas : le potentiomètre couvre 3 octaves quantifiées au demi-ton.
// Sans quantification, régler un potard sur une note juste est impossible.
float step_cv(int index, float transpose) {
  const float raw = synth::gParams.get(kStepParam[index]);
  const float semitones = std::round(raw * 36.0f) + std::round(transpose * 12.0f);
  return semitones;
}

float semitones_to_hz(float semitones) {
  return 55.0f * std::pow(2.0f, semitones / 12.0f);   // pas 0 = La1
}

int advance_cursor(int c, int length, Dir dir) {
  switch (dir) {
    case Dir::Forward:  return (c + 1) % length;
    case Dir::Backward: return (c + length - 1) % length;
    case Dir::PingPong:
      if (length <= 1) return 0;
      if (c + direction >= length) { direction = -1; return c - 1; }
      if (c + direction < 0) { direction = 1; return c + 1; }
      return c + direction;
    case Dir::Random: return int(rng.unipolar() * float(length)) % length;
  }
  return 0;
}

// --- tâche de service : LED de pas, afficheur, poussoirs, télémétrie -------
void housekeeping(void*) {
  std::array<uint8_t, 16> last_buttons{};
  last_buttons.fill(0xff);
  uint8_t last_step = 0xff;
  int display_cycle = 0;

  while (true) {
    // Poussoirs de pas : SEQ A porte les pas 1 à 8, SEQ B les pas 9 à 16.
    // Les entrées sont actives basses (tirage 10 k vers +3V3_DIGI).
    for (int half = 0; half < 2; ++half) {
      const int tranche = half == 0 ? hw::kTrancheSeqA : hw::kTrancheSeqB;
      const uint8_t now = dio::tranche_inputs(tranche);
      const uint8_t pressed = uint8_t(last_buttons[half] & ~now);
      for (int b = 0; b < 8; ++b) {
        if (!((pressed >> b) & 1)) continue;
        const int index = half * 8 + b;
        sequencer::cycle_step_mode(index);
        ESP_LOGD(TAG, "pas %d -> mode %u", index + 1,
                 unsigned(g_modes[index].load()));
      }
      last_buttons[half] = now;
    }

    // LED de pas sur le MAX7219 : DIG4 = pas 1-8, DIG5 = pas 9-16.
    // Un pas actif est allumé, le pas courant clignote en s'inversant.
    uint16_t leds = 0;
    for (int i = 0; i < sequencer::kSteps; ++i) {
      if (mode_of(i) != StepMode::Off) leds |= uint16_t(1u << i);
    }
    const uint8_t step = g_step.load();
    leds ^= uint16_t(1u << step);
    segment_display::set_step_leds(leds);

    // L'afficheur alterne BPM et numéro de pas plutôt que d'écraser l'un
    // par l'autre à chaque tour, comme le faisait la version précédente.
    const float bpm = float(g_bpm_milli.load()) / 1000.0f;
    if (++display_cycle >= 40) {
      display_cycle = 0;
      segment_display::show_step(step);
    } else if (display_cycle == 10) {
      segment_display::show_bpm(bpm);
    }

    if (step != last_step) {
      telemetry::set_sequencer_state(bpm, step);
      last_step = step;
    }
    vTaskDelay(pdMS_TO_TICKS(25));
  }
}
}  // namespace

namespace sequencer {

void init() {
  synth::gParams.set(Param::Tempo, 0.333f);
  synth::gParams.set(Param::GateLength, 0.5f);
  synth::gParams.set(Param::SeqLength, 0.47f);   // 8 pas
  synth::gParams.set(Param::SeqDirection, 0.1f); // avant
  synth::gParams.set(Param::SeqSlide, 0.15f);
  // Motif de démarrage : une basse simple, pour qu'il sorte du son à la
  // première mise sous tension sans toucher un seul potentiomètre.
  const uint8_t start[8] = {1, 1, 0, 2, 1, 0, 3, 1};
  for (int i = 0; i < kSteps; ++i)
    g_modes[i].store(i < 8 ? start[i] : uint8_t(StepMode::Off));
  for (int i = 0; i < kSteps; ++i)
    synth::gParams.set(kStepParam[i], (i % 8) * 0.06f + 0.2f);
  ESP_LOGI(TAG, "Séquenceur %d pas prêt (horloge à l'échantillon)", kSteps);
}

void start() {
  xTaskCreatePinnedToCore(housekeeping, "seq_ui", 3072, nullptr, 9, nullptr, 1);
}

Out tick(float ext_clock, bool clocked, float ext_reset,
         float transpose, float transpose2) {
  Out out;
  auto& p = synth::gParams;

  const int length = active_length();
  const Dir dir = active_direction();
  const float bpm = 40.0f + 200.0f * p.get(Param::Tempo);
  g_bpm_milli.store(uint32_t(bpm * 1000.0f), std::memory_order_relaxed);

  if (reset_in.rising(ext_reset) || g_reset_request.exchange(false)) {
    cursor = 0; phase = 0.0f; direction = 1;
  }

  bool step_edge = false;
  if (clocked) {
    // Horloge externe : un front montant = un pas. La période mesurée sert à
    // reconstruire une phase, donc à honorer Gate Length comme en interne.
    since_edge += 1.0f;
    if (clock_in.rising(ext_clock)) {
      if (since_edge > 8.0f && since_edge < float(hw::kSampleRate) * 8.0f)
        clock_period = since_edge;
      since_edge = 0.0f;
      step_edge = true;
    }
    phase = clock_period > 1.0f ? std::min(since_edge / clock_period, 1.0f) : 0.0f;
  } else {
    // Swing : un pas sur deux est allongé, le suivant raccourci d'autant.
    const float swing = (p.get(Param::Swing) - 0.5f) * 0.66f;
    const float shape = (cursor & 1) ? (1.0f - swing) : (1.0f + swing);
    const float steps_per_second = bpm / 60.0f * 2.0f;   // doubles-croches
    phase += steps_per_second / (float(hw::kSampleRate) * std::max(0.1f, shape));
    if (phase >= 1.0f) { phase -= 1.0f; step_edge = true; }
  }

  if (step_edge && g_running.load(std::memory_order_relaxed)) {
    cursor = advance_cursor(cursor, length, dir);
    g_step.store(uint8_t(cursor), std::memory_order_relaxed);
    g_step2.store(uint8_t((cursor + length / 2) % length), std::memory_order_relaxed);
    clock_pulse = 0.005f * float(hw::kSampleRate);   // impulsion de 5 ms
  }

  const int idx = cursor;
  const int idx2 = (cursor + length / 2) % length;
  const StepMode mode = mode_of(idx);
  const StepMode mode2 = mode_of(idx2);

  // Gate : proportion du pas pendant laquelle il reste ouvert. En mode Slide,
  // le gate est maintenu (legato) et le glissando relie les deux hauteurs.
  const float gate_len = 0.05f + 0.9f * p.get(Param::GateLength);
  const bool on = mode != StepMode::Off && g_running.load(std::memory_order_relaxed);
  const bool slide = mode == StepMode::Slide;
  gate_open = on && (slide || phase < gate_len);

  const float cv = step_cv(idx, transpose);
  const float slide_time = slide ? (0.005f + p.get(Param::SeqSlide) * 0.25f) : 0.0f;
  const float hz = glide.process(semitones_to_hz(cv), slide_time, float(hw::kSampleRate));

  out.cv = std::clamp(cv / 60.0f, 0.0f, 1.0f);
  out.gate = gate_open ? 1.0f : 0.0f;
  out.accent = (gate_open && mode == StepMode::Accent) ? 1.0f : 0.0f;
  out.velocity = mode == StepMode::Accent ? 1.0f : 0.72f;
  out.frequency = hz;

  const bool on2 = mode2 != StepMode::Off && g_running.load(std::memory_order_relaxed);
  out.cv2 = std::clamp(step_cv(idx2, transpose2) / 60.0f, 0.0f, 1.0f);
  const float cv2 = step_cv(idx2, transpose2);
  const bool slide2 = mode2 == StepMode::Slide;
  out.frequency2 = glide2.process(semitones_to_hz(cv2),
                                  slide2 ? (0.005f + p.get(Param::SeqSlide) * 0.25f) : 0.0f,
                                  float(hw::kSampleRate));
  out.gate2 = (on2 && (slide2 || phase < gate_len)) ? 1.0f : 0.0f;

  if (clock_pulse > 0.0f) { out.clock = 1.0f; clock_pulse -= 1.0f; }

  out.note_start = gate_open && !prev_gate;
  out.note_end = !gate_open && prev_gate;
  prev_gate = gate_open;
  return out;
}

Snapshot snapshot() {
  return Snapshot{g_step.load(), g_step2.load(),
                  float(g_bpm_milli.load()) / 1000.0f, g_running.load()};
}
void set_running(bool running) { g_running.store(running); }
void toggle_running() { g_running.store(!g_running.load()); }
void reset_position() { g_reset_request.store(true); }
bool paraphonic() { return g_para.load(std::memory_order_relaxed); }
void toggle_paraphonic() { g_para.store(!g_para.load()); }

StepMode step_mode(int index) {
  return (index >= 0 && index < kSteps) ? mode_of(index) : StepMode::Off;
}

void set_step_mode(int index, StepMode mode) {
  if (index >= 0 && index < kSteps)
    g_modes[size_t(index)].store(uint8_t(mode), std::memory_order_relaxed);
}

void cycle_step_mode(int index) {
  if (index < 0 || index >= kSteps) return;
  const uint8_t next = uint8_t((g_modes[size_t(index)].load() + 1) & 0x03);
  g_modes[size_t(index)].store(next, std::memory_order_relaxed);
}

}  // namespace sequencer
