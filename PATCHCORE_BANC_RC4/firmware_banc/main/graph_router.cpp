#include "graph_router.h"
#include <cstddef>
#include "telemetry.h"

namespace patch {

GraphRouter gRouter;

GraphRouter::GraphRouter() {
  for (auto& route : routes_) {
    route.store(static_cast<uint8_t>(SourceId::None));
  }
}

void GraphRouter::connect(DestinationId destination, SourceId source) {
  routes_[static_cast<size_t>(destination)].store(
      static_cast<uint8_t>(source), std::memory_order_release);
  uint16_t active = 0;
  for (size_t i = 1; i < routes_.size(); ++i) {
    if (routes_[i].load(std::memory_order_relaxed) !=
        static_cast<uint8_t>(SourceId::None)) ++active;
  }
  telemetry::set_active_patch_count(active);
}

void GraphRouter::disconnect(DestinationId destination) {
  connect(destination, SourceId::None);
}

SourceId GraphRouter::connection(DestinationId destination) const {
  return static_cast<SourceId>(
      routes_[static_cast<size_t>(destination)].load(std::memory_order_acquire));
}

float source_value(SourceId source, const SourceFrame& f) {
  switch (source) {
    case SourceId::Vco1Saw: return f.vco1_saw;
    case SourceId::Vco1Pulse: return f.vco1_pulse;
    case SourceId::Vco2Saw: return f.vco2_saw;
    case SourceId::Vco2Pulse: return f.vco2_pulse;
    case SourceId::Noise: return f.noise;
    case SourceId::VcfOut: return f.vcf_out;
    case SourceId::VcaOut: return f.vca_out;
    case SourceId::DriveOut: return f.drive_out;
    case SourceId::FxOut: return f.fx_out;
    case SourceId::EnvVcf: return f.env_vcf;
    case SourceId::EnvVca: return f.env_vca;
    case SourceId::Lfo1: return f.lfo1;
    case SourceId::Lfo2: return f.lfo2;
    case SourceId::SeqCv: return f.seq_cv;
    case SourceId::SeqGate: return f.seq_gate;
    case SourceId::Velocity: return f.velocity;
    case SourceId::Vco1Sub: return f.vco1_sub;
    case SourceId::MixOut: return f.mix_out;
    case SourceId::SampleHold: return f.sample_hold;
    case SourceId::RandomOut: return f.random_out;
    case SourceId::SlewOut: return f.slew_out;
    case SourceId::AttenAOut: return f.atten_a;
    case SourceId::AttenBOut: return f.atten_b;
    case SourceId::CvMixOut: return f.cv_mix;
    case SourceId::SeqCv2: return f.seq_cv2;
    case SourceId::SeqGate2: return f.seq_gate2;
    case SourceId::SeqAccent: return f.seq_accent;
    case SourceId::ClockOut: return f.clock_out;
    case SourceId::KickOut: return f.kick_out;
    case SourceId::SnareOut: return f.snare_out;
    case SourceId::HatsOut: return f.hats_out;
    case SourceId::PercOut: return f.perc_out;
    case SourceId::CvInA: return f.cv_in_a;
    case SourceId::CvInB: return f.cv_in_b;
    case SourceId::CvInC: return f.cv_in_c;
    case SourceId::CvInD: return f.cv_in_d;
    case SourceId::None:
    default: return 0.0f;
  }
}

float GraphRouter::resolve(DestinationId destination,
                           const SourceFrame& frame,
                           float default_value) const {
  const SourceId source = connection(destination);
  if (source == SourceId::None) return default_value;
  return source_value(source, frame);
}

} // namespace patch
