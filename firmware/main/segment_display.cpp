#include "segment_display.h"
#include "config.h"
#include <algorithm>
#include <array>
#include <cmath>
#include "driver/gpio.h"

namespace {
constexpr std::array<uint8_t, 16> kDigits{
    0x7E, 0x30, 0x6D, 0x79, 0x33, 0x5B, 0x5F, 0x70,
    0x7F, 0x7B, 0x77, 0x1F, 0x4E, 0x3D, 0x4F, 0x47};

void pulse(gpio_num_t pin) {
  gpio_set_level(pin, 1);
  gpio_set_level(pin, 0);
}

void write_raw(uint8_t address, uint8_t value) {
  gpio_set_level(hw::MAX7219_LOAD, 0);
  uint16_t data = static_cast<uint16_t>(address) << 8 | value;
  for (int bit = 15; bit >= 0; --bit) {
    gpio_set_level(hw::MAX7219_CLK, 0);
    gpio_set_level(hw::MAX7219_DIN, (data >> bit) & 1);
    gpio_set_level(hw::MAX7219_CLK, 1);
  }
  gpio_set_level(hw::MAX7219_LOAD, 1);
}

// Ombre des 8 digits : on ne réécrit que ce qui change, et surtout on
// n'efface jamais les digits qui ne nous appartiennent pas.
std::array<uint8_t, 9> shadow{};

void write_digit(uint8_t digit, uint8_t value) {
  if (digit < 1 || digit > 8) return;
  if (shadow[digit] == value) return;
  shadow[digit] = value;
  write_raw(digit, value);
}

void clear_display() {           // digits 1..4 seulement
  for (uint8_t digit = 1; digit <= 4; ++digit) write_digit(digit, 0);
}

void write_number(uint16_t value, uint8_t digits) {
  for (uint8_t pos = 1; pos <= digits; ++pos) {
    write_digit(pos, kDigits[value % 10]);
    value /= 10;
  }
}
}  // namespace

namespace segment_display {

void init() {
  gpio_config_t config{
      .pin_bit_mask =
          (1ULL << hw::MAX7219_DIN) |
          (1ULL << hw::MAX7219_CLK) |
          (1ULL << hw::MAX7219_LOAD),
      .mode = GPIO_MODE_OUTPUT,
      .pull_up_en = GPIO_PULLUP_DISABLE,
      .pull_down_en = GPIO_PULLDOWN_DISABLE,
      .intr_type = GPIO_INTR_DISABLE,
  };
  gpio_config(&config);
  gpio_set_level(hw::MAX7219_CLK, 0);
  gpio_set_level(hw::MAX7219_LOAD, 1);

  write_raw(0x0F, 0x00);  // display test off
  write_raw(0x0C, 0x01);  // normal operation
  write_raw(0x0B, 0x07);  // scan all 8 digits
  write_raw(0x09, 0x00);  // no BCD decode
  set_brightness(5);
  shadow.fill(0xff);
  for (uint8_t digit = 1; digit <= 8; ++digit) write_digit(digit, 0);
}

void show_bpm(float bpm) {
  const uint16_t value =
      static_cast<uint16_t>(std::clamp(std::lround(bpm), 0L, 999L));
  clear_display();
  write_number(value, 3);
  write_digit(4, kDigits[11]);   // "b" comme marqueur compact de BPM
}

void show_step(uint8_t step) {
  clear_display();
  const uint8_t shown = uint8_t(step + 1);
  write_digit(1, kDigits[shown % 10]);
  if (shown >= 10) write_digit(2, kDigits[shown / 10]);
  write_digit(3, 0x5B);   // "S" de step
}

void set_step_leds(uint16_t mask) {
  write_digit(5, uint8_t(mask & 0xff));          // DIG4 : pas 1 à 8
  write_digit(6, uint8_t((mask >> 8) & 0xff));   // DIG5 : pas 9 à 16
}

void show_pattern(uint8_t pattern) {
  clear_display();
  write_number(pattern, 2);
  write_digit(3, 0x67);   // "P" de pattern
}

void set_brightness(uint8_t level) {
  write_raw(0x0A, std::min<uint8_t>(level, 15));
}

}  // namespace segment_display
