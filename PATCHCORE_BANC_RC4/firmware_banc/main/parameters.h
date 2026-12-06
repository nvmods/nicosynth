#pragma once
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstddef>

namespace synth {
enum class Param : uint16_t {
  Vco1Tune, Vco1Fine, Vco1Wave, Vco1Pwm, MixVco1Level, Vco1Fm,
  Vco1Sync, Vco1Glide, Vco2Tune, Vco2Fine, Vco2Wave, Vco2Pwm,
  MixVco2Level, Vco2Fm, Vco2Ring, Vco2Detune, Cutoff, Resonance,
  FilterEnvAmount, Drive, Keytrack, FilterMorph, VcfA, VcfD,
  VcfS, VcfR, VcaA, VcaD, VcaS, VcaR,
  VelToVcf, VelToVca, Lfo1Rate, Lfo1ToPitch, Lfo1ToFilter, Lfo2Rate,
  Lfo2ToPitch, Lfo2ToFilter, NoiseLevel, ExtLevel, Master, ChorusAmount,
  DelayMix, FilterDryWet, ChorusSend, DelaySend, DelayTime, DelayFeedback,
  ChorusRate, ChorusDepth, Tempo, Swing, GateLength, SeqStep1,
  SeqStep2, SeqStep3, SeqStep4, SeqStep5, SeqStep6, SeqStep7,
  SeqStep8, SeqStep9, SeqStep10, SeqStep11, SeqStep12, SeqStep13,
  SeqStep14, SeqStep15, SeqStep16, SeqLength, SeqDirection, SeqSlide,
  VcaGain, VcaCvAmount, VcaOffset, RndRate, RndRange, RndSlew,
  RndProbability, UtilAttenA, UtilAttenB, UtilOffset, UtilCvMix, DrumKickTune,
  DrumKickDecay, DrumKickDrive, DrumSnareTune, DrumSnareSnap, DrumSnareDecay, DrumHatTone,
  DrumHatClosed, DrumHatOpen, DrumPercTone, DrumPercDecay, DrumPercType, EucKickLength,
  EucKickFill, EucKickRotate, EucSnareLength, EucSnareFill, EucSnareRotate, EucHatLength,
  EucHatFill, EucHatRotate, EucPercLength, EucPercFill, EucPercRotate, LoopLevel1,
  LoopLevel2, LoopLevel3, LoopLevel4, LoopLength, LoopInput, LoopFade,
  LoopSpeed, CvOutOffsetA, CvOutOffsetB, CvOutOffsetC, CvOutOffsetD, CvInGainA,
  CvInGainB, CvInGainC, CvInGainD, CvInRawA, CvInRawB, CvInRawC,
  CvInRawD,
  Count
};

class ParameterStore {
 public:
  ParameterStore() {
    for (auto& v : physical_) v.store(0.0f);
    for (auto& v : virtual_) v.store(0.0f);
    for (auto& v : pickup_anchor_) v.store(0.0f);
    for (auto& v : virtual_active_) v.store(false);
  }

  // Écriture des ADC/potentiomètres. Une commande virtuelle reste prioritaire
  // jusqu'à ce que le potentiomètre physique soit réellement déplacé.
  void set(Param id, float value) {
    value = clamp(value);
    const auto i = index(id);
    physical_[i].store(value, std::memory_order_relaxed);
    if (virtual_active_[i].load(std::memory_order_relaxed)) {
      const float anchor = pickup_anchor_[i].load(std::memory_order_relaxed);
      const float target = virtual_[i].load(std::memory_order_relaxed);
      const float before = anchor - target;
      const float now = value - target;
      const bool close_enough = std::fabs(now) <= kPickupWindow;
      const bool crossed = (before < 0.0f && now >= 0.0f) ||
                           (before > 0.0f && now <= 0.0f);
      if (close_enough || crossed)
        virtual_active_[i].store(false, std::memory_order_release);
    }
  }

  // Écriture par le Launchpad. Le moteur lit cette valeur jusqu'à la reprise
  // physique ; l'ancre est la position actuelle du vrai potentiomètre.
  void set_override(Param id, float value) {
    const auto i = index(id);
    virtual_[i].store(clamp(value), std::memory_order_relaxed);
    pickup_anchor_[i].store(physical_[i].load(std::memory_order_relaxed),
                            std::memory_order_relaxed);
    virtual_active_[i].store(true, std::memory_order_release);
  }

  void clear_override(Param id) {
    virtual_active_[index(id)].store(false, std::memory_order_release);
  }

  bool override_active(Param id) const {
    return virtual_active_[index(id)].load(std::memory_order_acquire);
  }

  float get(Param id) const {
    const auto i = index(id);
    return virtual_active_[i].load(std::memory_order_acquire)
             ? virtual_[i].load(std::memory_order_relaxed)
             : physical_[i].load(std::memory_order_relaxed);
  }

  float get_physical(Param id) const {
    return physical_[index(id)].load(std::memory_order_relaxed);
  }

 private:
  static constexpr float kPickupWindow = 0.025f;  // fenêtre autour de la valeur virtuelle
  static constexpr std::size_t kCount = static_cast<std::size_t>(Param::Count);
  static std::size_t index(Param id) { return static_cast<std::size_t>(id); }
  static float clamp(float v) {
    if (v < 0.0f) return 0.0f;
    if (v > 1.0f) return 1.0f;
    return v;
  }

  std::array<std::atomic<float>, kCount> physical_;
  std::array<std::atomic<float>, kCount> virtual_;
  std::array<std::atomic<float>, kCount> pickup_anchor_;
  std::array<std::atomic<bool>, kCount> virtual_active_;
};

extern ParameterStore gParams;
}  // namespace synth
