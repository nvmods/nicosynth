#pragma once
#include <cstdint>

namespace launchpad_surface {
void init();
void start();
void on_midi(uint8_t status, uint8_t data1, uint8_t data2);
}
