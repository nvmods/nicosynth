#pragma once
#include <cstdint>
// API réservée pour le futur étage analogique. RC1: bypass matériel, VCF DSP actif.
namespace analog {
enum class Mode : uint8_t { Bypass=0,Lp3=1,Bp2=2,Hp3=3 };
void init();void set_cv(float,float);void set_mode(Mode);void refresh_mode_from_switches();Mode mode();bool engaged();
}
