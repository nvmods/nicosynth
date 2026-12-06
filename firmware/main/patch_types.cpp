#include "patch_types.h"

namespace patch {

SignalType source_type(SourceId s) {
  switch (s) {
    case SourceId::Vco1Saw:
    case SourceId::Vco1Pulse:
    case SourceId::Vco2Saw:
    case SourceId::Vco2Pulse:
    case SourceId::Noise:
    case SourceId::VcfOut:
    case SourceId::VcaOut:
    case SourceId::DriveOut:
    case SourceId::FxOut:
    case SourceId::Vco1Sub:
    case SourceId::MixOut:
    case SourceId::KickOut:
    case SourceId::SnareOut:
    case SourceId::HatsOut:
    case SourceId::PercOut:
      return SignalType::Audio;

    case SourceId::EnvVcf:
    case SourceId::EnvVca:
    case SourceId::Lfo1:
    case SourceId::Lfo2:
    case SourceId::SeqCv:
    case SourceId::Velocity:
    case SourceId::SampleHold:
    case SourceId::RandomOut:
    case SourceId::SlewOut:
    case SourceId::AttenAOut:
    case SourceId::AttenBOut:
    case SourceId::CvMixOut:
    case SourceId::SeqCv2:
    case SourceId::CvInA:
    case SourceId::CvInB:
    case SourceId::CvInC:
    case SourceId::CvInD:
      return SignalType::Modulation;

    case SourceId::SeqGate:
    case SourceId::SeqGate2:
    case SourceId::SeqAccent:
    case SourceId::ClockOut:
      return SignalType::Gate;

    default:
      return SignalType::None;
  }
}

bool is_compatible(AcceptedType accepted, SignalType actual) {
  switch (accepted) {
    case AcceptedType::Audio: return actual == SignalType::Audio;
    case AcceptedType::Modulation: return actual == SignalType::Modulation;
    case AcceptedType::Gate: return actual == SignalType::Gate;
    case AcceptedType::AnySignal: return actual != SignalType::None;
    case AcceptedType::GateOrAudio:
      return actual == SignalType::Gate || actual == SignalType::Audio;
  }
  return false;
}

} // namespace patch
