#pragma once
#include <cstdint>

namespace dio {
void init();
void start();

// Registre "UI" en tête de chaîne 74HC165 (backplane) :
//   bit0 = poussoir encodeur, bit1..bit5 = SOFT1..SOFT5,
//   bit6/bit7 = réserve (tirages 10 kΩ, jamais flottants).
uint8_t ui_inputs();

uint8_t tranche_inputs(int t);
void set_tranche_leds(int t, uint8_t v);
void flush_leds();
} // namespace dio
