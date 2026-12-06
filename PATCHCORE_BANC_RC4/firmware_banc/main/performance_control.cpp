#include "performance_control.h"
#include <array>
#include <atomic>
#include <cstddef>

namespace {
using performance::Override;
using performance::Switch;
constexpr std::size_t kSwitchCount = static_cast<std::size_t>(Switch::Count);
std::array<std::atomic<int8_t>, kSwitchCount> overrides{};
std::array<std::atomic<uint16_t>, 4> patterns{};
std::array<std::atomic<uint16_t>, 4> accents{};
std::atomic<bool> pattern_on{true};
std::atomic<bool> fill_on{false};
std::atomic<int> current_rhythm_step{0};

bool valid_voice(int voice) { return voice >= 0 && voice < 4; }
bool valid_step(int step) { return step >= 0 && step < 16; }
std::size_t idx(Switch id) { return static_cast<std::size_t>(id); }

// Switch::Count sert de valeur de remplissage dans plusieurs tables de la
// surface Launchpad (drum_controls par exemple). Un appel accidentel avec
// cette valeur indexerait le tableau d'overrides hors bornes, sur des
// std::atomic : corruption silencieuse plutôt que plantage franc.
bool valid(Switch id) { return idx(id) < overrides.size(); }
}  // namespace

namespace performance {

void init() {
  for (auto& v : overrides) v.store(static_cast<int8_t>(Override::Follow));
  for (auto& v : patterns) v.store(0);
  for (auto& v : accents) v.store(0);
  pattern_on.store(true);
  fill_on.store(false);
  current_rhythm_step.store(0);
}

bool effective(Switch id, bool physical_value) {
  if (!valid(id)) return physical_value;
  const auto ov = static_cast<Override>(overrides[idx(id)].load(std::memory_order_relaxed));
  if (ov == Override::Follow) return physical_value;
  return ov == Override::On;
}

Override override_value(Switch id) {
  if (!valid(id)) return Override::Follow;
  return static_cast<Override>(overrides[idx(id)].load(std::memory_order_relaxed));
}

void set_override(Switch id, Override value) {
  if (!valid(id)) return;
  overrides[idx(id)].store(static_cast<int8_t>(value), std::memory_order_relaxed);
}

void toggle_override(Switch id, bool physical_value) {
  set_override(id, effective(id, physical_value) ? Override::Off : Override::On);
}

void follow_physical(Switch id) { set_override(id, Override::Follow); }

void set_pattern_enabled(bool enabled) { pattern_on.store(enabled, std::memory_order_relaxed); }
bool pattern_enabled() { return pattern_on.load(std::memory_order_relaxed); }
void toggle_pattern_enabled() { set_pattern_enabled(!pattern_enabled()); }

void toggle_pattern_step(int voice, int step) {
  if (!valid_voice(voice) || !valid_step(step)) return;
  patterns[std::size_t(voice)].fetch_xor(uint16_t(1u << step), std::memory_order_relaxed);
}

void toggle_pattern_accent(int voice, int step) {
  if (!valid_voice(voice) || !valid_step(step)) return;
  accents[std::size_t(voice)].fetch_xor(uint16_t(1u << step), std::memory_order_relaxed);
}

void clear_pattern_voice(int voice) {
  if (!valid_voice(voice)) return;
  patterns[std::size_t(voice)].store(0, std::memory_order_relaxed);
  accents[std::size_t(voice)].store(0, std::memory_order_relaxed);
}

void clear_patterns() { for (int v = 0; v < 4; ++v) clear_pattern_voice(v); }
uint16_t pattern_bits(int voice) { return valid_voice(voice) ? patterns[std::size_t(voice)].load() : 0; }
uint16_t accent_bits(int voice) { return valid_voice(voice) ? accents[std::size_t(voice)].load() : 0; }

bool pattern_hit(int voice, int step) {
  return pattern_enabled() && valid_voice(voice) && valid_step(step) &&
         ((pattern_bits(voice) >> step) & 1u);
}

bool pattern_accent(int voice, int step) {
  return valid_voice(voice) && valid_step(step) && ((accent_bits(voice) >> step) & 1u);
}

void set_fill(bool active) { fill_on.store(active, std::memory_order_relaxed); }
bool fill() { return fill_on.load(std::memory_order_relaxed); }
void publish_rhythm_step(int step) { current_rhythm_step.store(step & 15, std::memory_order_relaxed); }
int rhythm_step() { return current_rhythm_step.load(std::memory_order_relaxed); }

}  // namespace performance
