#pragma once
#include "patch_types.h"
#include <array>
#include <cstddef>
#include <atomic>

namespace patch {

// Un champ par source de patch. Généré depuis machine.py : toute source
// absente d'ici renverrait silencieusement 0.
struct SourceFrame {
  float vco1_saw = 0.0f;
  float vco1_pulse = 0.0f;
  float vco2_saw = 0.0f;
  float vco2_pulse = 0.0f;
  float noise = 0.0f;
  float vcf_out = 0.0f;
  float vca_out = 0.0f;
  float drive_out = 0.0f;
  float fx_out = 0.0f;
  float env_vcf = 0.0f;
  float env_vca = 0.0f;
  float lfo1 = 0.0f;
  float lfo2 = 0.0f;
  float seq_cv = 0.0f;
  float seq_gate = 0.0f;
  float velocity = 0.0f;
  float vco1_sub = 0.0f;
  float mix_out = 0.0f;
  float sample_hold = 0.0f;
  float random_out = 0.0f;
  float slew_out = 0.0f;
  float atten_a = 0.0f;
  float atten_b = 0.0f;
  float cv_mix = 0.0f;
  float seq_cv2 = 0.0f;
  float seq_gate2 = 0.0f;
  float seq_accent = 0.0f;
  float clock_out = 0.0f;
  float kick_out = 0.0f;
  float snare_out = 0.0f;
  float hats_out = 0.0f;
  float perc_out = 0.0f;
  float cv_in_a = 0.0f;
  float cv_in_b = 0.0f;
  float cv_in_c = 0.0f;
  float cv_in_d = 0.0f;
};

class GraphRouter {
 public:
  GraphRouter();
  void connect(DestinationId destination, SourceId source);
  void disconnect(DestinationId destination);
  SourceId connection(DestinationId destination) const;
  float resolve(DestinationId destination,
                const SourceFrame& frame,
                float default_value) const;

 private:
  std::array<std::atomic<uint8_t>,
             static_cast<size_t>(DestinationId::Count)> routes_;
};

extern GraphRouter gRouter;
float source_value(SourceId source, const SourceFrame& frame);

} // namespace patch
