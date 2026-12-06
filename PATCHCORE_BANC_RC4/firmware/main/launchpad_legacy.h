#pragma once
#include <cstdint>

// Protocole commun Launchpad Mini MK1/MK2 / Launchpad S en layout X-Y.
namespace launchpad_legacy {

constexpr uint16_t kNovationVendorId = 0x1235;
constexpr int kGridSize = 8;

// Valeurs documentées par Novation. Les bits de copie de buffer sont inclus
// dans les couleurs solides afin de rester compatibles avec le matériel Legacy.
enum class Color : uint8_t {
  Off = 0,
  DimRed = 13,
  Red = 15,
  DimGreen = 28,
  DimAmber = 29,
  Orange = 47,
  Green = 60,
  Yellow = 62,
  Amber = 63,
};

constexpr uint8_t grid_note(int row, int col) {
  return uint8_t((row << 4) | col);
}
constexpr uint8_t side_note(int row) { return grid_note(row, 8); }
constexpr uint8_t top_cc(int col) { return uint8_t(104 + col); }

bool decode_grid(uint8_t note, int& row, int& col);
bool decode_side(uint8_t note, int& row);
bool decode_top(uint8_t cc, int& col);
uint8_t usb_midi_cin(uint8_t status);

}  // namespace launchpad_legacy
