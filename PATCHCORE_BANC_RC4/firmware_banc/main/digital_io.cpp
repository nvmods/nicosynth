#include "digital_io.h"
#include "config.h"
#include "shift_bus.h"
#include "switches.h"
#include <cstddef>
#include <array>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace {
constexpr int kUiByte = 0;
constexpr int kSwitchBytes = 1 + hw::kNumTranches;

std::array<uint8_t, kSwitchBytes> stable{};
std::array<std::array<uint8_t, 8>, kSwitchBytes> debounce{};

void task(void*) {
  shift_bus::InputSnapshot snap{};
  while (true) {
    shift_bus::copy_inputs(snap);
    for (int i = 0; i < kSwitchBytes; ++i) {
      const uint8_t now = snap[size_t(i)];
      for (int b = 0; b < 8; ++b) {
        const bool n = (now >> b) & 1u;
        const bool o = (stable[size_t(i)] >> b) & 1u;
        if (n != o) {
          if (++debounce[size_t(i)][size_t(b)] >= 4) {
            stable[size_t(i)] ^= uint8_t(1u << b);
            debounce[size_t(i)][size_t(b)] = 0;
          }
        } else {
          debounce[size_t(i)][size_t(b)] = 0;
        }
      }
    }
    for (int t = 0; t < hw::kNumTranches; ++t)
      sw::publish(t, stable[size_t(1 + t)]);
    vTaskDelay(pdMS_TO_TICKS(1));
  }
}
} // namespace

namespace dio {
void init() { stable.fill(0xff); for(int t=0;t<hw::kNumTranches;++t) sw::publish(t,0xff); }
void start() { xTaskCreatePinnedToCore(task, "digital_io", 3072, nullptr, 11, nullptr, 1); }

uint8_t ui_inputs() { return stable[kUiByte]; }
uint8_t tranche_inputs(int t) {
  return (t >= 0 && t < hw::kNumTranches) ? stable[size_t(1 + t)] : 0xff;
}
void set_tranche_leds(int t, uint8_t v) { shift_bus::set_leds(t, v); }
void flush_leds() { shift_bus::flush(); }
} // namespace dio
