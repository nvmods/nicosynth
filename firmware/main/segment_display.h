#pragma once
#include <cstdint>

namespace segment_display {

void init();

// DIG0..DIG3 portent l'afficheur 4 digits, DIG4 et DIG5 les 16 LED de pas du
// séquenceur. Les écritures sont indépendantes : afficher le BPM n'éteint plus
// les LED de pas, ce que faisait la version précédente en repartant d'un
// clear() global à chaque rafraîchissement.
void set_step_leds(uint16_t mask);   // bit 0 = pas 1 ... bit 15 = pas 16
void show_bpm(float bpm);
void show_step(uint8_t step);
void show_pattern(uint8_t pattern);
void set_brightness(uint8_t level);

}  // namespace segment_display
