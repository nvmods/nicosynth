#include "launchpad_surface.h"
#include "audio.h"
#include "config.h"
#include "launchpad_legacy.h"
#include "parameters.h"
#include "performance_control.h"
#include "sequencer.h"
#include "switches.h"
#include "usb_midi_host.h"
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace {
using launchpad_legacy::Color;
using performance::Switch;
using synth::Param;
const char* TAG = "launchpad";

enum class Page : uint8_t { Drum = 0, Rhythm = 1, Seq = 2, Mix = 3 };
std::atomic<Page> page{Page::Drum};
std::atomic<bool> shift_held{false};
std::atomic<bool> clear_held{false};
std::atomic<int> selected_voice{0};
std::atomic<int> selected_seq_step{0};
bool was_connected = false;
std::array<uint8_t, 80> last_led{};

constexpr Param kEucLength[4] = {Param::EucKickLength, Param::EucSnareLength,
                                  Param::EucHatLength, Param::EucPercLength};
constexpr Param kEucFill[4] = {Param::EucKickFill, Param::EucSnareFill,
                                Param::EucHatFill, Param::EucPercFill};
constexpr Param kEucRotate[4] = {Param::EucKickRotate, Param::EucSnareRotate,
                                  Param::EucHatRotate, Param::EucPercRotate};
constexpr Param kSeqParam[16] = {
  Param::SeqStep1, Param::SeqStep2, Param::SeqStep3, Param::SeqStep4,
  Param::SeqStep5, Param::SeqStep6, Param::SeqStep7, Param::SeqStep8,
  Param::SeqStep9, Param::SeqStep10, Param::SeqStep11, Param::SeqStep12,
  Param::SeqStep13, Param::SeqStep14, Param::SeqStep15, Param::SeqStep16};
constexpr Param kMixParams[8] = {Param::Cutoff, Param::Resonance, Param::Drive,
                                  Param::MixVco1Level, Param::MixVco2Level, Param::DelayMix,
                                  Param::ChorusAmount, Param::Master};
constexpr float kMixDefaults[8] = {.45f, .25f, 0.f, .7f, .45f, .25f, .3f, .7f};
constexpr Switch kRhythmMutes[4] = {Switch::RhythmMuteKick, Switch::RhythmMuteSnare,
                                     Switch::RhythmMuteHats, Switch::RhythmMutePerc};
constexpr Switch kSurfaceOverrides[] = {
  Switch::RhythmRun, Switch::RhythmX2, Switch::RhythmDiv2, Switch::RhythmSwing,
  Switch::RhythmMuteKick, Switch::RhythmMuteSnare, Switch::RhythmMuteHats,
  Switch::RhythmMutePerc, Switch::DrumAccent, Switch::DrumMuteKick,
  Switch::DrumMuteSnare, Switch::DrumMuteHats, Switch::DrumMutePerc};

uint8_t c(Color color) { return static_cast<uint8_t>(color); }
Page current_page() { return page.load(std::memory_order_relaxed); }
bool shift_down() { return shift_held.load(std::memory_order_relaxed); }
bool clear_down() { return clear_held.load(std::memory_order_relaxed); }
int voice_selected() { return selected_voice.load(std::memory_order_relaxed); }
int seq_step_selected() { return selected_seq_step.load(std::memory_order_relaxed); }

bool euclid(int step, int length, int fill, int rotate) {
  if (length <= 0 || fill <= 0) return false;
  const int i = ((step - rotate) % length + length) % length;
  return ((i * fill) % length) < fill;
}

bool physical_for(Switch id) {
  switch (id) {
    case Switch::RhythmRun: return sw::closed(hw::kTrancheRhythm, 0);
    case Switch::RhythmX2: return sw::closed(hw::kTrancheRhythm, 1);
    case Switch::RhythmDiv2: return sw::closed(hw::kTrancheRhythm, 2);
    case Switch::RhythmSwing: return sw::closed(hw::kTrancheRhythm, 3);
    case Switch::RhythmMuteKick: return sw::closed(hw::kTrancheRhythm, 4);
    case Switch::RhythmMuteSnare: return sw::closed(hw::kTrancheRhythm, 5);
    case Switch::RhythmMuteHats: return sw::closed(hw::kTrancheRhythm, 6);
    case Switch::RhythmMutePerc: return sw::closed(hw::kTrancheRhythm, 7);
    case Switch::DrumAccent: return sw::closed(hw::kTrancheDrum, 4);
    case Switch::DrumMuteKick: return sw::closed(hw::kTrancheDrum, 5);
    case Switch::DrumMuteSnare: return sw::closed(hw::kTrancheDrum, 6);
    case Switch::DrumMuteHats: return sw::closed(hw::kTrancheDrum, 7);
    case Switch::DrumMutePerc: return false;
    default: return false;
  }
}

bool effective(Switch id) { return performance::effective(id, physical_for(id)); }
void toggle(Switch id) {
  if (clear_down()) performance::follow_physical(id);
  else performance::toggle_override(id, physical_for(id));
}
void set_virtual(Param id, float value) { synth::gParams.set_override(id, value); }
void clear_virtual(Param id) { synth::gParams.clear_override(id); }

void set_grid(std::array<uint8_t,80>& led, int row, int col, Color color) {
  if (row >= 0 && row < 8 && col >= 0 && col < 8) led[std::size_t(row * 8 + col)] = c(color);
}
void set_side(std::array<uint8_t,80>& led, int row, Color color) {
  if (row >= 0 && row < 8) led[std::size_t(64 + row)] = c(color);
}
void set_top(std::array<uint8_t,80>& led, int col, Color color) {
  if (col >= 0 && col < 8) led[std::size_t(72 + col)] = c(color);
}

bool send_led(int index, uint8_t value) {
  if (index < 64) {
    const int row = index / 8, col = index % 8;
    return usb_midi_host::send(0x90, launchpad_legacy::grid_note(row, col), value);
  } else if (index < 72) {
    return usb_midi_host::send(0x90, launchpad_legacy::side_note(index - 64), value);
  } else {
    return usb_midi_host::send(0xb0, launchpad_legacy::top_cc(index - 72), value);
  }
}

void render_common(std::array<uint8_t,80>& led) {
  // Boutons supérieurs Legacy : Up=Shift, Down=Clear, Left=Run,
  // Right=Reset, Session/User1/User2/Mixer = pages.
  set_top(led, 0, shift_down() ? Color::Amber : Color::DimAmber);
  set_top(led, 1, clear_down() ? Color::Red : Color::DimRed);
  set_top(led, 2, sequencer::snapshot().running ? Color::Green : Color::Red);
  set_top(led, 3, Color::Yellow);
  for (int p = 0; p < 4; ++p)
    set_top(led, 4 + p, p == int(current_page()) ? Color::Amber : Color::DimGreen);
}

void render_drum(std::array<uint8_t,80>& led) {
  const int play = performance::rhythm_step();
  for (int voice = 0; voice < 4; ++voice) {
    const uint16_t bits = performance::pattern_bits(voice);
    const uint16_t accents = performance::accent_bits(voice);
    for (int step = 0; step < 16; ++step) {
      const int row = voice * 2 + step / 8;
      const int col = step % 8;
      Color color = Color::Off;
      if ((bits >> step) & 1u) color = ((accents >> step) & 1u) ? Color::Orange : Color::Green;
      if (step == play) color = ((bits >> step) & 1u) ? Color::Amber : Color::DimAmber;
      set_grid(led, row, col, color);
    }
  }
  set_side(led, 0, effective(Switch::DrumMuteKick) ? Color::Red : Color::DimGreen);
  set_side(led, 1, effective(Switch::DrumMuteSnare) ? Color::Red : Color::DimGreen);
  set_side(led, 2, effective(Switch::DrumMuteHats) ? Color::Red : Color::DimGreen);
  set_side(led, 3, effective(Switch::DrumMutePerc) ? Color::Red : Color::DimGreen);
  set_side(led, 4, performance::pattern_enabled() ? Color::Green : Color::Red);
  set_side(led, 5, effective(Switch::DrumAccent) ? Color::Orange : Color::DimAmber);
  set_side(led, 6, Color::Red);
  set_side(led, 7, performance::fill() ? Color::Amber : Color::DimAmber);
}

void render_rhythm(std::array<uint8_t,80>& led) {
  auto& p = synth::gParams;
  const int length = 1 + int(p.get(kEucLength[voice_selected()]) * 15.f + .5f);
  const int fill_level = int(p.get(kEucFill[voice_selected()]) * 15.f + .5f);
  const int fill_steps = int(p.get(kEucFill[voice_selected()]) * float(length) + .5f);
  const int rotate = int(p.get(kEucRotate[voice_selected()]) * 15.f + .5f);
  for (int i = 0; i < 16; ++i) {
    set_grid(led, i / 8, i % 8, i == length - 1 ? Color::Green : Color::DimGreen);
    set_grid(led, 2 + i / 8, i % 8, i == fill_level ? Color::Amber : Color::DimAmber);
    set_grid(led, 4 + i / 8, i % 8, i == rotate ? Color::Orange : Color::DimRed);
    const bool hit = euclid(i, length, std::min(fill_steps, length), rotate);
    set_grid(led, 6 + i / 8, i % 8, hit ? Color::Green : Color::Off);
  }
  for (int v = 0; v < 4; ++v) {
    const bool muted = effective(kRhythmMutes[v]);
    set_side(led, v, muted ? Color::Red : (v == voice_selected() ? Color::Amber : Color::DimGreen));
  }
  set_side(led, 4, effective(Switch::RhythmX2) ? Color::Green : Color::DimRed);
  set_side(led, 5, effective(Switch::RhythmDiv2) ? Color::Green : Color::DimRed);
  set_side(led, 6, effective(Switch::RhythmSwing) ? Color::Amber : Color::DimAmber);
  set_side(led, 7, effective(Switch::RhythmRun) ? Color::Green : Color::Red);
}

void render_seq(std::array<uint8_t,80>& led) {
  for (int step = 0; step < 16; ++step) {
    Color color = Color::Off;
    switch (sequencer::step_mode(step)) {
      case sequencer::StepMode::On: color = Color::Green; break;
      case sequencer::StepMode::Accent: color = Color::Orange; break;
      case sequencer::StepMode::Slide: color = Color::Yellow; break;
      default: color = Color::DimRed; break;
    }
    if (step == seq_step_selected()) color = Color::Amber;
    set_grid(led, step / 8, step % 8, color);
  }
  const int note = int(std::round(synth::gParams.get(kSeqParam[seq_step_selected()]) * 36.f));
  for (int n = 0; n <= 36; ++n)
    set_grid(led, 2 + n / 8, n % 8, n == note ? Color::Green : ((n % 12) == 0 ? Color::DimAmber : Color::Off));
  set_grid(led, 7, 0, sequencer::snapshot().running ? Color::Green : Color::Red);
  set_grid(led, 7, 1, Color::Yellow);
  set_grid(led, 7, 2, sequencer::paraphonic() ? Color::Amber : Color::DimAmber);
  set_grid(led, 7, 3, Color::Orange);
  set_grid(led, 7, 4, Color::DimRed);
  set_grid(led, 7, 5, Color::DimGreen);
  set_grid(led, 7, 6, Color::Yellow);
  set_grid(led, 7, 7, Color::Yellow);
}

void render_mix(std::array<uint8_t,80>& led) {
  for (int col = 0; col < 8; ++col) {
    const int level = int(std::round(synth::gParams.get(kMixParams[col]) * 7.f));
    for (int row = 0; row < 8; ++row) {
      const int from_bottom = 7 - row;
      Color color = Color::Off;
      if (from_bottom <= level) color = row <= 1 ? Color::Red : (row <= 3 ? Color::Amber : Color::Green);
      set_grid(led, row, col, color);
    }
    set_side(led, col, Color::DimAmber);
  }
}

void refresh_leds(bool force = false) {
  std::array<uint8_t,80> led{};
  led.fill(c(Color::Off));
  render_common(led);
  switch (current_page()) {
    case Page::Drum: render_drum(led); break;
    case Page::Rhythm: render_rhythm(led); break;
    case Page::Seq: render_seq(led); break;
    case Page::Mix: render_mix(led); break;
  }
  for (int i = 0; i < int(led.size()); ++i) {
    if (force || led[std::size_t(i)] != last_led[std::size_t(i)]) {
      if (send_led(i, led[std::size_t(i)]))
        last_led[std::size_t(i)] = led[std::size_t(i)];
    }
  }
}

void handle_drum_grid(int row, int col) {
  const int voice = row / 2;
  const int step = (row & 1) * 8 + col;
  if (clear_down()) performance::clear_pattern_voice(voice);
  else if (shift_down()) performance::toggle_pattern_accent(voice, step);
  else performance::toggle_pattern_step(voice, step);
}

void handle_rhythm_grid(int row, int col) {
  const int value = (row & 1) * 8 + col;
  if (row < 2) set_virtual(kEucLength[voice_selected()], float(value) / 15.f);
  else if (row < 4) set_virtual(kEucFill[voice_selected()], float(value) / 15.f);
  else if (row < 6) set_virtual(kEucRotate[voice_selected()], float(value) / 15.f);
  // Les deux dernières lignes sont un aperçu calculé, non une quatrième commande.
}

void handle_seq_grid(int row, int col) {
  if (row < 2) {
    selected_seq_step.store(row * 8 + col, std::memory_order_relaxed);
    if (!shift_down()) sequencer::cycle_step_mode(seq_step_selected());
    return;
  }
  if (row < 7) {
    const int note = (row - 2) * 8 + col;
    if (note <= 36) set_virtual(kSeqParam[seq_step_selected()], float(note) / 36.f);
    return;
  }
  auto& p = synth::gParams;
  if (col == 0) sequencer::toggle_running();
  else if (col == 1) sequencer::reset_position();
  else if (col == 2) sequencer::toggle_paraphonic();
  else if (col == 3) {
    int d = int(p.get(Param::SeqDirection) * 4.f) & 3;
    d = (d + 1) & 3; set_virtual(Param::SeqDirection, (float(d) + .5f) / 4.f);
  } else if (col == 4) set_virtual(Param::SeqLength, p.get(Param::SeqLength) - 1.f / 15.f);
  else if (col == 5) set_virtual(Param::SeqLength, p.get(Param::SeqLength) + 1.f / 15.f);
  else if (col == 6) set_virtual(kSeqParam[seq_step_selected()], p.get(kSeqParam[seq_step_selected()]) - 12.f / 36.f);
  else if (col == 7) set_virtual(kSeqParam[seq_step_selected()], p.get(kSeqParam[seq_step_selected()]) + 12.f / 36.f);
}

void handle_mix_grid(int row, int col) { set_virtual(kMixParams[col], float(7 - row) / 7.f); }

void handle_side(int row, bool pressed) {
  if (current_page() == Page::Drum) {
    if (row == 7) { performance::set_fill(pressed); return; }
    if (!pressed) return;
    const Switch drum_controls[6] = {Switch::DrumMuteKick, Switch::DrumMuteSnare,
      Switch::DrumMuteHats, Switch::DrumMutePerc, Switch::Count, Switch::DrumAccent};
    if (row <= 3 || row == 5) toggle(drum_controls[row]);
    else if (row == 4) performance::toggle_pattern_enabled();
    else if (row == 6) performance::clear_patterns();
  } else if (current_page() == Page::Rhythm && pressed) {
    if (row < 4) {
      if (shift_down()) toggle(kRhythmMutes[row]);
      else if (clear_down()) {
        clear_virtual(kEucLength[row]);
        clear_virtual(kEucFill[row]);
        clear_virtual(kEucRotate[row]);
      } else {
        selected_voice.store(row, std::memory_order_relaxed);
      }
    } else {
      const Switch id = row == 4 ? Switch::RhythmX2 :
                        row == 5 ? Switch::RhythmDiv2 :
                        row == 6 ? Switch::RhythmSwing : Switch::RhythmRun;
      toggle(id);
    }
  } else if (current_page() == Page::Mix && pressed && shift_down()) {
    set_virtual(kMixParams[row], kMixDefaults[row]);
  }
}

void release_surface_overrides() {
  for (const Switch id : kSurfaceOverrides) performance::follow_physical(id);
  for (int v = 0; v < 4; ++v) {
    clear_virtual(kEucLength[v]);
    clear_virtual(kEucFill[v]);
    clear_virtual(kEucRotate[v]);
  }
  for (const Param id : kSeqParam) clear_virtual(id);
  clear_virtual(Param::SeqDirection);
  clear_virtual(Param::SeqLength);
  for (const Param id : kMixParams) clear_virtual(id);
  performance::set_fill(false);
}

void task(void*) {
  while (true) {
    const bool connected = usb_midi_host::connected();
    if (connected && !was_connected) {
      last_led.fill(0xff);
      // Reset puis layout X-Y, conformément au protocole Legacy.
      usb_midi_host::send(0xb0, 0, 0);
      usb_midi_host::send(0xb0, 0, 1);
      ESP_LOGI(TAG, "Launchpad Mini Legacy connecté");
      refresh_leds(true);
    } else if (connected) {
      refresh_leds(false);
    } else if (!connected && was_connected) {
      release_surface_overrides();
      ESP_LOGI(TAG, "surface Launchpad absente; commandes et potentiomètres rendus à la façade");
    }
    was_connected = connected;
    vTaskDelay(pdMS_TO_TICKS(20));
  }
}
}  // namespace

namespace launchpad_surface {

void init() { last_led.fill(0xff); }
void start() { xTaskCreatePinnedToCore(task, "launchpad_ui", 4096, nullptr, 7, nullptr, 1); }

void on_midi(uint8_t status, uint8_t data1, uint8_t data2) {
  const uint8_t type = status & 0xf0;
  const bool pressed = type == 0x90 && data2 != 0;
  if (type == 0xb0) {
    int top = -1;
    if (!launchpad_legacy::decode_top(data1, top)) return;
    const bool down = data2 != 0;
    if (top == 0) { shift_held.store(down, std::memory_order_relaxed); return; }
    if (top == 1) { clear_held.store(down, std::memory_order_relaxed); return; }
    if (!down) return;
    if (top == 2) sequencer::toggle_running();
    else if (top == 3) sequencer::reset_position();
    else if (top >= 4) page.store(static_cast<Page>(top - 4), std::memory_order_relaxed);
    return;
  }
  if (type != 0x80 && type != 0x90) return;
  int row = -1, col = -1;
  if (launchpad_legacy::decode_side(data1, row)) { handle_side(row, pressed); return; }
  if (!pressed || !launchpad_legacy::decode_grid(data1, row, col)) return;
  switch (current_page()) {
    case Page::Drum: handle_drum_grid(row, col); break;
    case Page::Rhythm: handle_rhythm_grid(row, col); break;
    case Page::Seq: handle_seq_grid(row, col); break;
    case Page::Mix: handle_mix_grid(row, col); break;
  }
}

}  // namespace launchpad_surface
