// RC1: garde-fou. L'ancien étage SSI2164 n'est pas monté; aucun accès SPI.
#include "analog.h"
namespace analog {
void init() {}
void set_cv(float,float) {}
void set_mode(Mode) {}
void refresh_mode_from_switches() {}
Mode mode() { return Mode::Bypass; }
bool engaged() { return false; }
}
