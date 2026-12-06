#pragma once
#include <array>
#include <cstdint>
#include "config.h"

// Bus d'E/S série V4.5-RC4 BANC.
//
// Une transaction SPI3 de 8 octets fait simultanément :
//   - sortir l'image des 74HC595 (ADC /CS, AUX, LED, source de patch) ;
//   - rentrer l'image des 74HC165 (UI, interrupteurs, destinations patch).
//
// Le verrouillage des 595 intervient APRES le transfert. L'image des 165
// capturée au début du transfert correspond donc à la source de patch qui
// était active avant la transaction. Cette propriété permet un balayage
// pipeliné : lire la source N tout en préparant la source N+1.
namespace shift_bus {

using InputSnapshot = std::array<uint8_t, hw::kInputChainBytes>;

void init();

// Sélection /CS d'un MCP3208. -1 = aucun. La source de patch active et les
// autres sorties de la chaîne sont conservées.
void select_adc(int tranche);

void set_aux(uint8_t bits);
// Modifie seulement les bits sélectionnés, pour partager AUX entre filtre et USB.
void update_aux(uint8_t mask, uint8_t value);
void set_leds(int tranche, uint8_t value);
void flush();

// Capture les 165 avec la source actuellement active, puis verrouille
// next_source sur les 595. next_source vaut 0..35 ou -1 pour toutes les
// sorties de patch en haute impédance.
void patch_step(int next_source, InputSnapshot& captured);

// Dernière image logique reçue des 165. bit0 conserve la même convention
// que l'ancien lecteur bit-bang.
void copy_inputs(InputSnapshot& out);

} // namespace shift_bus
