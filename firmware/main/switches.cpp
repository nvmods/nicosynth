#include "switches.h"
#include "config.h"
#include <array>
#include <atomic>

namespace {
std::array<std::atomic<uint8_t>, hw::kNumTranches> state{};
}

namespace sw {

void publish(int tranche, uint8_t bits) {
  if (tranche >= 0 && tranche < hw::kNumTranches)
    state[tranche].store(bits, std::memory_order_relaxed);
}

bool closed(int tranche, int bit) {
  if (tranche < 0 || tranche >= hw::kNumTranches || bit < 0 || bit > 7) return false;
  return ((state[tranche].load(std::memory_order_relaxed) >> bit) & 1) == 0;
}

int three_way(int tranche, int bit_a, int bit_b) {
  if (closed(tranche, bit_a)) return 1;
  if (closed(tranche, bit_b)) return 2;
  return 0;
}

}  // namespace sw
