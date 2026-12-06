#pragma once
#include <cstdint>

// État des 49 interrupteurs de façade, publié par la chaîne 74HC165 et lu par
// le moteur audio. Sans ce pont, les interrupteurs étaient anti-rebondis puis
// jetés : aucun n'agissait sur le son.
//
// Les contacts sont actifs bas (tirage 10 kΩ vers +3V3_DIGI) ; `closed()`
// masque cette convention pour que le moteur raisonne en booléens simples.
namespace sw {

void publish(int tranche, uint8_t bits);
bool closed(int tranche, int bit);

// Trois positions à partir de deux contacts adjacents, pour les sélecteurs de
// type « LP / BP / HP » : aucun fermé = position 0, le premier = 1, le second = 2.
int three_way(int tranche, int bit_a, int bit_b);

}  // namespace sw
