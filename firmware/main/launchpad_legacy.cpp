#include "launchpad_legacy.h"

namespace launchpad_legacy {

bool decode_grid(uint8_t note, int& row, int& col) {
  row = int(note >> 4);
  col = int(note & 0x0f);
  return row >= 0 && row < 8 && col >= 0 && col < 8;
}

bool decode_side(uint8_t note, int& row) {
  row = int(note >> 4);
  return row >= 0 && row < 8 && (note & 0x0f) == 8;
}

bool decode_top(uint8_t cc, int& col) {
  col = int(cc) - 104;
  return col >= 0 && col < 8;
}

uint8_t usb_midi_cin(uint8_t status) {
  switch (status & 0xf0) {
    case 0x80: return 0x08;  // Note Off
    case 0x90: return 0x09;  // Note On
    case 0xa0: return 0x0a;  // Poly pressure
    case 0xb0: return 0x0b;  // Control Change
    case 0xc0: return 0x0c;  // Program Change
    case 0xd0: return 0x0d;  // Channel pressure
    case 0xe0: return 0x0e;  // Pitch bend
    default: return 0x0f;
  }
}

}  // namespace launchpad_legacy
