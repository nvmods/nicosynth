#include "../firmware/main/dsp.h"
#include <cassert>
#include <cmath>
#include <iostream>
#include <vector>

static std::vector<int> simulate(bool x2, bool div2, bool swing,
                                 int periods = 12, int period = 120) {
  dsp::RhythmClock c;
  std::vector<int> events;
  for (int t = 0; t < periods * period; ++t) {
    const float clock = (t % period == 0) ? 1.0f : 0.0f;
    if (c.tick(clock, x2, div2, swing, 48000.0f)) events.push_back(t);
  }
  return events;
}

int main() {
  const auto x1 = simulate(false, false, false);
  const auto x2 = simulate(true, false, false);
  const auto d2 = simulate(false, true, false);
  const auto neutral = simulate(true, true, false);
  const auto swung = simulate(true, false, true);

  assert(x1.size() == 12);
  assert(x2.size() == 23);      // 12 fronts + 11 milieux, le premier sans période connue
  assert(d2.size() == 6);
  assert(neutral.size() == 12);

  // Après acquisition de la période, le x2 swing alterne 80/40 échantillons
  // pour une période maître de 120 échantillons.
  bool found_80_40 = false;
  for (size_t i = 2; i + 1 < swung.size(); ++i) {
    const int a = swung[i] - swung[i - 1];
    const int b = swung[i + 1] - swung[i];
    if (a == 80 && b == 40) { found_80_40 = true; break; }
  }
  assert(found_80_40);

  // L'accent passe bien dans les enveloppes de percussion.
  dsp::Kick kick;
  kick.trigger(1.35f);
  const float accented = std::fabs(kick.tick(0.5f, 0.5f, 0.2f, false, 48000.0f));
  dsp::Kick normal;
  normal.trigger(1.0f);
  const float plain = std::fabs(normal.tick(0.5f, 0.5f, 0.2f, false, 48000.0f));
  assert(accented > plain);

  // Deux enveloppes de hats distinctes : une queue ouverte peut être chokee.
  dsp::HiHat hats;
  hats.trigger(true, 1.0f);
  for (int i = 0; i < 100; ++i) (void)hats.tick(0.5f, 0.2f, 1.0f, 48000.0f);
  const float before = hats.open_env.y;
  hats.choke();
  assert(hats.open_env.y < before * 0.1f);

  std::cout << "DRUM/RHYTHM tests OK\n";
}
