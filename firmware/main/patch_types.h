#pragma once
#include <cstdint>

namespace patch {

enum class SignalType : uint8_t {
  None,
  Audio,
  Modulation,
  Gate
};

enum class AcceptedType : uint8_t {
  Audio,
  Modulation,
  Gate,
  AnySignal,
  GateOrAudio
};

// 36 sources logiques, balayées par 5 x 74HC595 en V4.4.2.
enum class SourceId : uint8_t {
  None = 0,
  Vco1Saw = 1,
  Vco1Pulse = 2,
  Vco2Saw = 3,
  Vco2Pulse = 4,
  Noise = 5,
  VcfOut = 6,
  VcaOut = 7,
  DriveOut = 8,
  FxOut = 9,
  EnvVcf = 10,
  EnvVca = 11,
  Lfo1 = 12,
  Lfo2 = 13,
  SeqCv = 14,
  SeqGate = 15,
  Velocity = 16,
  Vco1Sub = 17,
  MixOut = 18,
  SampleHold = 19,
  RandomOut = 20,
  SlewOut = 21,
  AttenAOut = 22,
  AttenBOut = 23,
  CvMixOut = 24,
  SeqCv2 = 25,
  SeqGate2 = 26,
  SeqAccent = 27,
  ClockOut = 28,
  KickOut = 29,
  SnareOut = 30,
  HatsOut = 31,
  PercOut = 32,
  CvInA = 33,
  CvInB = 34,
  CvInC = 35,
  CvInD = 36
};

enum class DestinationId : uint8_t {
  None = 0,
  Vco1PitchMod,
  Vco1PwmMod,
  Vco1FmMod,
  Vco1SyncIn,
  Vco2PitchMod,
  Vco2PwmMod,
  Vco2FmMod,
  Vco2SyncIn,
  VcfAudioIn,
  VcfCutoffMod,
  VcfResonanceMod,
  VcfDriveMod,
  EnvGateIn,
  EnvRetrigIn,
  EnvVelocityIn,
  Lfo1RateMod,
  Lfo2RateMod,
  LfoResetIn,
  LfoClockIn,
  MixInputA,
  MixInputB,
  MixInputC,
  VcaAudioIn,
  VcaCvIn,
  VcaGainCv,
  SeqClockIn,
  SeqResetIn,
  SeqTransposeIn,
  SeqLenCv,
  SeqSlideCv,
  SeqTranspose2In,
  FxAudioIn,
  DelayTimeMod,
  DelayFeedbackMod,
  ChorusDepthMod,
  RndTrigIn,
  RndSampleIn,
  RndSlewIn,
  DrumKickTrig,
  DrumSnareTrig,
  DrumHatTrig,
  DrumPercTrig,
  EucClockIn,
  EucResetIn,
  EucFillCv,
  LoopRecTrig,
  LoopPlayTrig,
  LoopOverdubTrig,
  LoopClearTrig,
  CvOutSrcA,
  CvOutSrcB,
  CvOutSrcC,
  CvOutSrcD,
  UtilAttenAIn,
  UtilAttenBIn,
  UtilMixAIn,
  UtilMixBIn,
  Count
};

struct PatchEvent {
  DestinationId destination;
  SourceId source;
  bool compatible;
};

SignalType source_type(SourceId source);
bool is_compatible(AcceptedType accepted, SignalType actual);

} // namespace patch
