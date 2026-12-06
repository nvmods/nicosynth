#pragma once
#include <cstdint>

// État de performance pilotable par une surface externe. Les overrides sont
// tri-état : Follow respecte l'interrupteur physique, Off et On l'imposent.
// Cela évite qu'un Launchpad branché rende les commandes de façade inutiles.
namespace performance {

enum class Switch : uint8_t {
  RhythmRun,
  RhythmX2,
  RhythmDiv2,
  RhythmSwing,
  RhythmMuteKick,
  RhythmMuteSnare,
  RhythmMuteHats,
  RhythmMutePerc,
  DrumAccent,
  DrumMuteKick,
  DrumMuteSnare,
  DrumMuteHats,
  DrumMutePerc,
  Count
};

enum class Override : int8_t { Follow = -1, Off = 0, On = 1 };

void init();
bool effective(Switch id, bool physical_value);
Override override_value(Switch id);
void set_override(Switch id, Override value);
void toggle_override(Switch id, bool physical_value);
void follow_physical(Switch id);

// Motif additionnel 4 voix x 16 pas, édité par le Launchpad. Il s'ajoute aux
// rythmes euclidiens et utilise exactement la même horloge RHYTHM.
void set_pattern_enabled(bool enabled);
bool pattern_enabled();
void toggle_pattern_enabled();
void toggle_pattern_step(int voice, int step);
void toggle_pattern_accent(int voice, int step);
void clear_pattern_voice(int voice);
void clear_patterns();
uint16_t pattern_bits(int voice);
uint16_t accent_bits(int voice);
bool pattern_hit(int voice, int step);
bool pattern_accent(int voice, int step);

void set_fill(bool active);
bool fill();
void publish_rhythm_step(int step);
int rhythm_step();

}  // namespace performance
