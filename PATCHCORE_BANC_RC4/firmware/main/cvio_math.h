#pragma once
#include <algorithm>
#include <cmath>

namespace cvio_math {
// ADC 0..3.3V; +/-5V maps 0.15..3.15V. Gain 0..1 -> x0..x2.
inline float input(float raw, float gain, bool attenuate, bool quantize) {
  float v = ((std::clamp(raw,0.f,1.f)-0.5f)*2.2f) * std::clamp(gain,0.f,1.f)*2.f;
  if (attenuate) v *= 0.5f;
  v = std::clamp(v,-1.f,1.f);
  // ±1 correspond à ±5 V. À 1 V/octave, un demi-ton vaut 1/60.
  if (quantize) v = std::round(v*60.f)/60.f;
  return v;
}
inline unsigned dac_code(float normalized) { return unsigned((std::clamp(normalized,-1.f,1.f)*.5f+.5f)*4000.f+.5f); }
inline float output(float signal, float offset, bool unipolar) {
  float v = signal + offset;
  return unipolar ? std::clamp(v,0.f,1.f) : std::clamp(v,-1.f,1.f);
}
}
