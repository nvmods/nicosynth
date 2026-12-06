#include "audio.h"
#include "config.h"
#include "dsp.h"
#include "parameters.h"
#include "graph_router.h"
#include "sequencer.h"
#include "switches.h"
#include "cvio.h"
#include "cvio_math.h"
#include "looper_link.h"
#include "telemetry.h"
#include "performance_control.h"
#include <cstddef>
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include "driver/i2s_std.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace synth { ParameterStore gParams; }

namespace {
constexpr performance::Switch kRhythmMuteSwitches[4] = {
  performance::Switch::RhythmMuteKick, performance::Switch::RhythmMuteSnare,
  performance::Switch::RhythmMuteHats, performance::Switch::RhythmMutePerc};
using synth::Param;
using patch::DestinationId;
constexpr float SR = float(hw::kSampleRate);
const char* TAG = "audio";
i2s_chan_handle_t tx = nullptr;

// --- LFO avec formes d'onde, remise à zéro et synchronisation d'horloge ----
struct Lfo {
  float phase = 0.0f;
  dsp::GateDetect clock, reset;
  float clock_period = 0.0f, clock_count = 0.0f;

  float tick(float rate, float wave, bool sync, float clock_in, bool clocked,
             float reset_in, dsp::Rng& rng, float& sample_hold) {
    if (reset.rising(reset_in)) phase = 0.0f;

    float hz = 0.03f + rate * rate * 30.0f;
    if (clocked) {
      // Mesure la période de l'horloge patchée et s'y verrouille.
      ++clock_count;
      if (clock.rising(clock_in)) {
        if (clock_count > 4.0f && clock_count < SR * 4.0f) clock_period = clock_count;
        clock_count = 0.0f;
        if (sync) phase = 0.0f;
      }
      if (clock_period > 1.0f) hz = SR / clock_period;
    }

    const float prev = phase;
    phase += hz / SR;
    if (phase >= 1.0f) {
      phase -= 1.0f;
      sample_hold = rng.bipolar_noise();   // une nouvelle valeur par cycle
    }
    (void)prev;

    if (wave < 0.25f) return std::sin(2.0f * dsp::kPi * phase);       // sinus
    if (wave < 0.50f) return 1.0f - 4.0f * std::fabs(phase - 0.5f);   // triangle
    if (wave < 0.75f) return phase < 0.5f ? 1.0f : -1.0f;             // carré
    return 1.0f - 2.0f * phase;                                       // rampe
  }
};

// --- Delay stéréo simple + chorus ------------------------------------------
constexpr int kDelayMax = int(SR * 0.75f);   // 750 ms
constexpr int kChorusMax = 2048;
float delay_buf[kDelayMax];
float chorus_buf[kChorusMax];
dsp::DelayLine delay_line, chorus_line;
float chorus_phase = 0.0f;

// --- état du moteur ---------------------------------------------------------
dsp::Osc o1, o2;
dsp::SubOsc sub;
dsp::ADSR amp_env, amp_env2, filter_env;
bool prev_gate2_state = false;
dsp::Slew portamento2;
dsp::SVF filter;
dsp::Slew portamento;
dsp::Rng rng;
Lfo lfo1, lfo2;
dsp::GateDetect env_gate_in, env_retrig_in, rnd_trig_in;
dsp::Kick kick; dsp::Snare snare; dsp::HiHat hats; dsp::Perc2 perc;
dsp::GateDetect kick_in, snare_in, hat_in, perc_in, euc_reset_in;
dsp::RhythmClock rhythm_clock;
int euc_step = 0;
dsp::Slew rnd_slew;
dsp::OnePole cutoff_smooth;
float lfo1_sh = 0.0f, lfo2_sh = 0.0f;
std::atomic<float> cv_out_pending[4] = {0.0f, 0.0f, 0.0f, 0.0f};
dsp::GateDetect loop_rec, loop_play, loop_dub, loop_clear;

// Piste visée par les déclenchements : les quatre premiers interrupteurs de la
// tranche LOOPER, le plus bas fermé l'emporte.
int loop_track() {
  for (int i = 0; i < 4; ++i)
    if (sw::closed(hw::kTrancheLoop, i)) return i;
  return 0;
}
bool prev_gate_state = false;

// La trame de sources PERSISTE d'un échantillon à l'autre. Elle était
// réinitialisée à zéro à chaque tour, ce qui rendait tout patch rebouclé
// silencieux : brancher VCF OUT sur VCF AUDIO IN lisait un champ pas encore
// calculé, donc 0. En la conservant, une source lue avant d'être produite
// renvoie sa valeur de l'échantillon précédent — exactement le retard d'un
// échantillon qu'on attend d'une boucle de patch analogique.
patch::SourceFrame frame;
dsp::GateDetect sync1_det, sync2_det;
float sample_hold_value = 0.0f, random_value = 0.0f;

// note_on/note_off viennent d'une autre tâche : sans atomique, la tâche audio
// pouvait lire une fréquence à moitié écrite. C'était une course de données.
std::atomic<float> manual_freq{110.0f};
std::atomic<float> manual_velocity{1.0f};
std::atomic<bool> manual_gate{false};
std::atomic<bool> manual_active{false};

float map_cutoff(float x) { return 20.0f * std::pow(900.0f, dsp::clamp01(x)); }
float midi_to_hz(int n) { return 440.0f * std::pow(2.0f, (n - 69) / 12.0f); }

void render(int16_t* out, size_t frames) {
  auto& p = synth::gParams;
  auto& R = patch::gRouter;

  // Un câble branché doit être détecté une fois par bloc, pas par échantillon.
  const bool clock_patched =
      R.connection(DestinationId::LfoClockIn) != patch::SourceId::None;
  const bool seq_clock_patched =
      R.connection(DestinationId::SeqClockIn) != patch::SourceId::None;
  const bool gate_patched =
      R.connection(DestinationId::EnvGateIn) != patch::SourceId::None;
  const bool vca_audio_patched =
      R.connection(DestinationId::VcaAudioIn) != patch::SourceId::None;
  const bool para = sequencer::paraphonic();

  const float glide_time = 0.001f + p.get(Param::Vco1Glide) * 0.4f;

  // --- interrupteurs de façade, lus une fois par bloc ----------------------
  const bool expo_env = sw::closed(hw::kTrancheEnv, 2);        // ENV : Expo
  const bool env_loop = sw::closed(hw::kTrancheEnv, 0);        // ENV : Loop
  const int oct1 = (sw::closed(hw::kTrancheVco1, 0) ? -1 : 0)
                 + (sw::closed(hw::kTrancheVco1, 1) ? 1 : 0);  // VCO1 : Oct -/+
  const int oct2 = (sw::closed(hw::kTrancheVco2, 0) ? -1 : 0)
                 + (sw::closed(hw::kTrancheVco2, 1) ? 1 : 0);
  const bool ring_on = sw::closed(hw::kTrancheVco2, 2);        // VCO2 : Ring
  const bool sub_on = sw::closed(hw::kTrancheVco1, 3);         // VCO1 : Sub
  const bool sync1_on = sw::closed(hw::kTrancheVco1, 2);       // VCO1 : Sync
  const bool sync2_on = sw::closed(hw::kTrancheVco2, 3);       // VCO2 : Sync
  const int vcf_mode = sw::three_way(hw::kTrancheVcf, 0, 1);   // VCF : LP/BP, HP
  const bool vcf_3pole = sw::closed(hw::kTrancheVcf, 2);       // VCF : 3 poles
  // RC1 : le VCF numérique reste actif, même avec le commutateur Analog.
  const float lfo1_wave = sw::closed(hw::kTrancheLfo, 0) ? 0.6f : 0.1f;
  const float lfo2_wave = sw::closed(hw::kTrancheLfo, 2) ? 0.8f : 0.3f;
  const bool lfo1_sync = sw::closed(hw::kTrancheLfo, 1);
  const bool lfo2_sync = sw::closed(hw::kTrancheLfo, 3);
  const bool mono_mix = sw::closed(hw::kTrancheMix, 2);        // MIX : Mono
  const bool vca_expo = !sw::closed(hw::kTrancheVca, 0);       // VCA : Lin / Exp
  const bool vca_drive = sw::closed(hw::kTrancheVca, 1);
  const bool vca_bypass = sw::closed(hw::kTrancheVca, 2);
  const bool rnd_quantize = sw::closed(hw::kTrancheRnd, 1);    // RANDOM : Quantize
  const bool rnd_source_ext = sw::closed(hw::kTrancheRnd, 0);
  const bool util_inv_a = sw::closed(hw::kTrancheUtil, 0);
  const bool util_inv_b = sw::closed(hw::kTrancheUtil, 1);
  const bool util_dc = sw::closed(hw::kTrancheUtil, 2);
  const bool fx_bypass = sw::closed(hw::kTrancheFx, 2);
  const bool fx_ping = sw::closed(hw::kTrancheFx, 1);
  const bool kick909 = sw::closed(hw::kTrancheDrum, 0);
  const bool snare_bright = sw::closed(hw::kTrancheDrum, 1);
  const bool hat_choke = sw::closed(hw::kTrancheDrum, 2);
  const bool perc_alt = sw::closed(hw::kTrancheDrum, 3);
  const bool drum_accent = performance::effective(performance::Switch::DrumAccent,
                                                   sw::closed(hw::kTrancheDrum, 4));
  const bool mute_kick = performance::effective(performance::Switch::DrumMuteKick,
                                                 sw::closed(hw::kTrancheDrum, 5));
  const bool mute_snare = performance::effective(performance::Switch::DrumMuteSnare,
                                                  sw::closed(hw::kTrancheDrum, 6));
  const bool mute_hats = performance::effective(performance::Switch::DrumMuteHats,
                                                 sw::closed(hw::kTrancheDrum, 7));
  const bool mute_perc = performance::effective(performance::Switch::DrumMutePerc, false);
  const bool euc_run = performance::effective(performance::Switch::RhythmRun,
                                               sw::closed(hw::kTrancheRhythm, 0));
  const bool rhythm_x2 = performance::effective(performance::Switch::RhythmX2,
                                                 sw::closed(hw::kTrancheRhythm, 1));
  const bool rhythm_div2 = performance::effective(performance::Switch::RhythmDiv2,
                                                   sw::closed(hw::kTrancheRhythm, 2));
  const bool rhythm_swing = performance::effective(performance::Switch::RhythmSwing,
                                                    sw::closed(hw::kTrancheRhythm, 3));
  (void)vcf_3pole; (void)fx_ping;

  // Le morphing du filtre est piloté par le potentiomètre, mais le sélecteur
  // à trois positions impose LP, BP ou HP quand il est actionné.
  const float morph_override = vcf_mode == 0 ? -1.0f : (vcf_mode == 1 ? 0.5f : 1.0f);

  // En mode analogique le SVF numérique est court-circuité : filtrer deux fois
  // écraserait le spectre et rendrait le SSI2164 inaudible. Le numérique ne
  // fait plus que produire les tensions de commande.
  // Le choix du mode passe par la chaine 595 : il est fait par la tache des
  // commandes, jamais ici. La tache audio ne touche que le DAC de CV.

  for (size_t i = 0; i < frames; ++i) {
    patch::SourceFrame& f = frame;

    // --- 1. modulations disponibles avant tout le reste ---------------------
    const float lfo1_rate = dsp::clamp01(
        p.get(Param::Lfo1Rate) + R.resolve(DestinationId::Lfo1RateMod, f, 0.0f) * 0.5f);
    const float lfo2_rate = dsp::clamp01(
        p.get(Param::Lfo2Rate) + R.resolve(DestinationId::Lfo2RateMod, f, 0.0f) * 0.5f);
    const float lfo_reset = R.resolve(DestinationId::LfoResetIn, f, 0.0f);
    const float lfo_clock = R.resolve(DestinationId::LfoClockIn, f, 0.0f);

    f.lfo1 = lfo1.tick(lfo1_rate, lfo1_wave, lfo1_sync, lfo_clock, clock_patched,
                       lfo_reset, rng, lfo1_sh);
    f.lfo2 = lfo2.tick(lfo2_rate, lfo2_wave, lfo2_sync, lfo_clock, clock_patched,
                       lfo_reset, rng, lfo2_sh);

    // --- 2. séquenceur, cadencé à l'échantillon ----------------------------
    const float seq_clock = R.resolve(DestinationId::SeqClockIn, f, 0.0f);
    const float seq_reset = R.resolve(DestinationId::SeqResetIn, f, 0.0f);
    const float seq_tr = R.resolve(DestinationId::SeqTransposeIn, f, 0.0f);
    const float seq_tr2 = R.resolve(DestinationId::SeqTranspose2In, f, 0.0f);
    const sequencer::Out s =
        sequencer::tick(seq_clock, seq_clock_patched, seq_reset, seq_tr, seq_tr2);

    f.seq_cv = s.cv; f.seq_gate = s.gate;
    f.seq_cv2 = s.cv2; f.seq_gate2 = s.gate2;
    f.seq_accent = s.accent; f.clock_out = s.clock;
    f.velocity = s.velocity;

    // --- 3. gate et hauteur : séquenceur, câble de patch, ou jeu manuel -----
    const float ext_gate = R.resolve(DestinationId::EnvGateIn, f, s.gate);
    const float ext_retrig = R.resolve(DestinationId::EnvRetrigIn, f, 0.0f);
    f.velocity = R.resolve(DestinationId::EnvVelocityIn, f, s.velocity);

    const bool manual = manual_active.load(std::memory_order_relaxed);
    float base_hz = manual ? manual_freq.load(std::memory_order_relaxed) : s.frequency;
    bool gate_now;
    if (manual) gate_now = manual_gate.load(std::memory_order_relaxed);
    else if (gate_patched) gate_now = env_gate_in.rising(ext_gate) || env_gate_in.state();
    else gate_now = s.gate > 0.5f;

    // Mode Loop : l'enveloppe se relance seule dès qu'elle retombe au repos.
    if (env_loop && amp_env.idle()) { amp_env.retrigger(); filter_env.retrigger(); }
    if (gate_now != prev_gate_state) {
      amp_env.gate(gate_now);
      filter_env.gate(gate_now);
      prev_gate_state = gate_now;
    }
    if (env_retrig_in.rising(ext_retrig)) { amp_env.retrigger(); filter_env.retrigger(); }

    const float smooth_hz = portamento.process(base_hz, glide_time, SR);

    // Mode paraphonique : VCO 2 quitte la hauteur commune et suit la seconde
    // tête de lecture, avec sa propre enveloppe d'amplitude. Filtre, saturation
    // et effets restent partagés : deux lignes mélodiques, une seule couleur.
    const bool gate2_now = para && s.gate2 > 0.5f;
    if (gate2_now != prev_gate2_state) { amp_env2.gate(gate2_now); prev_gate2_state = gate2_now; }
    const float smooth_hz2 = para
        ? portamento2.process(s.frequency2, glide_time, SR) : smooth_hz;

    // --- 4. oscillateurs ----------------------------------------------------
    const float pitch1 = R.resolve(DestinationId::Vco1PitchMod, f, 0.0f);
    const float pitch2 = R.resolve(DestinationId::Vco2PitchMod, f, 0.0f);
    const float fm1 = R.resolve(DestinationId::Vco1FmMod, f, 0.0f);
    const float fm2 = R.resolve(DestinationId::Vco2FmMod, f, 0.0f);

    const float lfo_pitch = f.lfo1 * p.get(Param::Lfo1ToPitch) * 0.5f
                          + f.lfo2 * p.get(Param::Lfo2ToPitch) * 0.5f;

    o1.freq = smooth_hz * std::pow(2.0f,
        float(oct1) + (p.get(Param::Vco1Tune) - 0.5f) * 2.0f +
        (p.get(Param::Vco1Fine) - 0.5f) / 12.0f +
        pitch1 * 0.25f + lfo_pitch +
        fm1 * p.get(Param::Vco1Fm) * 2.0f);

    o2.freq = smooth_hz2 * std::pow(2.0f,
        float(oct2) + (p.get(Param::Vco2Tune) - 0.5f) * 2.0f +
        (p.get(Param::Vco2Fine) - 0.5f) / 12.0f +
        (p.get(Param::Vco2Detune) - 0.5f) / 24.0f +
        pitch2 * 0.25f + lfo_pitch +
        fm2 * p.get(Param::Vco2Fm) * 2.0f);

    const float pwm1 = R.resolve(DestinationId::Vco1PwmMod, f, 0.0f);
    const float pwm2 = R.resolve(DestinationId::Vco2PwmMod, f, 0.0f);
    o1.pw = std::clamp(0.05f + 0.9f * p.get(Param::Vco1Pwm) + pwm1 * 0.25f, 0.05f, 0.95f);
    o2.pw = std::clamp(0.05f + 0.9f * p.get(Param::Vco2Pwm) + pwm2 * 0.25f, 0.05f, 0.95f);

    const bool wrap1 = o1.advance(SR);
    const bool wrap2 = o2.advance(SR);

    // Hard sync : un front sur SYNC IN redémarre la phase.
    const float sync1 = R.resolve(DestinationId::Vco1SyncIn, f, 0.0f);
    const float sync2 = R.resolve(DestinationId::Vco2SyncIn, f, 0.0f);
    if (sync1_on && sync1_det.rising(sync1)) o1.hard_sync();
    if (sync2_on && sync2_det.rising(sync2)) o2.hard_sync();

    f.vco1_saw = o1.saw(SR);
    f.vco1_pulse = o1.pulse(SR);
    f.vco2_saw = o2.saw(SR);
    f.vco2_pulse = o2.pulse(SR);
    f.vco1_sub = sub.tick(wrap1) * (sub_on ? 1.0f : 0.0f);
    f.noise = rng.bipolar_noise();
    (void)wrap2;

    // --- 5. enveloppes ------------------------------------------------------
    const float fe = filter_env.tick(p.get(Param::VcfA), p.get(Param::VcfD),
                                     p.get(Param::VcfS), p.get(Param::VcfR), SR, expo_env);
    const float ae = amp_env.tick(p.get(Param::VcaA), p.get(Param::VcaD),
                                  p.get(Param::VcaS), p.get(Param::VcaR), SR, expo_env);
    const float ae2 = amp_env2.tick(p.get(Param::VcaA), p.get(Param::VcaD),
                                    p.get(Param::VcaS), p.get(Param::VcaR), SR, expo_env);
    f.env_vcf = fe; f.env_vca = ae;
    // Le VCA commun doit rester ouvert tant qu'une des deux voix sonne.
    const float voice_env = para ? std::max(ae, ae2) : ae;

    // --- 6. tranche RANDOM : S&H, aléatoire, slew --------------------------
    const float rnd_trig = R.resolve(DestinationId::RndTrigIn, f, s.clock);
    const float rnd_source = R.resolve(DestinationId::RndSampleIn, f, f.noise);
    if (rnd_trig_in.rising(rnd_trig)) {
      if (rng.unipolar() <= p.get(Param::RndProbability) + 0.05f) {
        float held = (rnd_source_ext ? rnd_source : rng.bipolar_noise())
                     * p.get(Param::RndRange);
        // Quantize : la tension retenue tombe sur un demi-ton, ce qui rend le
        // hasard jouable au lieu de produire des micro-intervalles.
        if (rnd_quantize) held = std::round(held * 24.0f) / 24.0f;
        sample_hold_value = held;
        random_value = rng.bipolar_noise() * p.get(Param::RndRange);
      }
    }
    const float slew_src = R.resolve(DestinationId::RndSlewIn, f, sample_hold_value);
    f.sample_hold = sample_hold_value;
    f.random_out = random_value;
    f.slew_out = rnd_slew.process(slew_src, 0.001f + p.get(Param::RndSlew) * 1.5f, SR);

    // --- 7. tranche UTIL : atténuverseurs, offset, mélangeur de CV ----------
    const float util_a_in = R.resolve(DestinationId::UtilAttenAIn, f, 0.0f);
    const float util_b_in = R.resolve(DestinationId::UtilAttenBIn, f, 0.0f);
    const float offset = util_dc ? dsp::bipolar(p.get(Param::UtilOffset)) : 0.0f;
    const float ga = dsp::bipolar(p.get(Param::UtilAttenA)) * (util_inv_a ? -1.0f : 1.0f);
    const float gb = dsp::bipolar(p.get(Param::UtilAttenB)) * (util_inv_b ? -1.0f : 1.0f);
    f.atten_a = util_a_in * ga + offset;
    f.atten_b = util_b_in * gb + offset;
    const float mix_x = R.resolve(DestinationId::UtilMixAIn, f, f.atten_a);
    const float mix_y = R.resolve(DestinationId::UtilMixBIn, f, f.atten_b);
    const float mix_bal = p.get(Param::UtilCvMix);
    f.cv_mix = mix_x * (1.0f - mix_bal) + mix_y * mix_bal;

    // --- 7bis. RHYTHM : quatre generateurs euclidiens ----------------------
    // x2, /2 et Swing agissent réellement sur l'horloge. Les deux rapports
    // sélectionnés ensemble s'annulent et reviennent à x1.
    const float euc_clock = R.resolve(DestinationId::EucClockIn, f, s.clock);
    const float euc_reset = R.resolve(DestinationId::EucResetIn, f, 0.0f);
    const float euc_fill = R.resolve(DestinationId::EucFillCv, f, 0.0f) +
                           (performance::fill() ? 1.0f : 0.0f);
    bool euc_pulse[4] = {false, false, false, false};
    bool trigger_accent[4] = {false, false, false, false};
    if (euc_reset_in.rising(euc_reset)) {
      euc_step = 0;
      rhythm_clock.reset();
    }
    const bool rhythm_edge = rhythm_clock.tick(euc_clock, rhythm_x2,
                                                rhythm_div2, rhythm_swing, SR);
    if (rhythm_edge && euc_run) {
      const int active_step = euc_step;
      const int pattern_step = active_step & 15;
      performance::publish_rhythm_step(pattern_step);
      const Param len[4] = {Param::EucKickLength, Param::EucSnareLength,
                            Param::EucHatLength, Param::EucPercLength};
      const Param fil[4] = {Param::EucKickFill, Param::EucSnareFill,
                            Param::EucHatFill, Param::EucPercFill};
      const Param rot[4] = {Param::EucKickRotate, Param::EucSnareRotate,
                            Param::EucHatRotate, Param::EucPercRotate};
      for (int v = 0; v < 4; ++v) {
        const int n = 1 + int(p.get(len[v]) * 15.0f + 0.5f);
        const int k = int(dsp::clamp01(p.get(fil[v]) + euc_fill * 0.5f) * float(n) + 0.5f);
        const int r = int(p.get(rot[v]) * float(n));
        const bool muted = performance::effective(kRhythmMuteSwitches[v],
                                                   sw::closed(hw::kTrancheRhythm, 4 + v));
        const bool euclidean = dsp::euclid(active_step, n, k, r);
        const bool launchpad_pattern = performance::pattern_hit(v, pattern_step);
        euc_pulse[v] = !muted && (euclidean || launchpad_pattern);
        trigger_accent[v] = drum_accent && (((active_step & 3) == 0) ||
                                             performance::pattern_accent(v, pattern_step));
      }
      euc_step = (euc_step + 1) & 0x3fffffff;
    }

    // --- 7ter. DRUM : quatre voix percussives ------------------------------
    // R.resolve() choisit soit le câble externe, soit la normalisation RHYTHM.
    // Il ne faut surtout pas refaire « || euc_pulse » après : cela mélangeait
    // les deux sources et annulait la priorité annoncée du câble externe.
    const bool kick_patched = R.connection(DestinationId::DrumKickTrig) != patch::SourceId::None;
    const bool snare_patched = R.connection(DestinationId::DrumSnareTrig) != patch::SourceId::None;
    const bool hat_patched = R.connection(DestinationId::DrumHatTrig) != patch::SourceId::None;
    const bool perc_patched = R.connection(DestinationId::DrumPercTrig) != patch::SourceId::None;
    const float kick_trig = R.resolve(DestinationId::DrumKickTrig, f,
                                      euc_pulse[0] ? 1.0f : 0.0f);
    const float snare_trig = R.resolve(DestinationId::DrumSnareTrig, f,
                                       euc_pulse[1] ? 1.0f : 0.0f);
    const float hat_trig = R.resolve(DestinationId::DrumHatTrig, f,
                                     euc_pulse[2] ? 1.0f : 0.0f);
    const float perc_trig = R.resolve(DestinationId::DrumPercTrig, f,
                                      euc_pulse[3] ? 1.0f : 0.0f);
    const float normal_level = 1.0f;
    const float accent_level = 1.35f;
    if (kick_in.rising(kick_trig))
      kick.trigger((drum_accent && kick_patched) ? accent_level :
                   (trigger_accent[0] ? accent_level : normal_level));
    if (snare_in.rising(snare_trig))
      snare.trigger((drum_accent && snare_patched) ? accent_level :
                    (trigger_accent[1] ? accent_level : normal_level));
    if (hat_in.rising(hat_trig)) {
      const bool accented = (drum_accent && hat_patched) || trigger_accent[2];
      if (hat_choke && !accented) hats.choke();
      hats.trigger(accented, accented ? accent_level : normal_level);
    }
    if (perc_in.rising(perc_trig))
      perc.trigger((drum_accent && perc_patched) ? accent_level :
                   (trigger_accent[3] ? accent_level : normal_level));

    f.kick_out = mute_kick ? 0.0f : kick.tick(p.get(Param::DrumKickTune),
        p.get(Param::DrumKickDecay), p.get(Param::DrumKickDrive), kick909, SR);
    f.snare_out = mute_snare ? 0.0f : snare.tick(p.get(Param::DrumSnareTune),
        p.get(Param::DrumSnareSnap), p.get(Param::DrumSnareDecay),
        snare_bright, rng, SR);
    f.hats_out = mute_hats ? 0.0f : hats.tick(p.get(Param::DrumHatTone),
        p.get(Param::DrumHatClosed), p.get(Param::DrumHatOpen), SR);
    f.perc_out = mute_perc ? 0.0f : perc.tick(p.get(Param::DrumPercTone),
                           p.get(Param::DrumPercDecay),
                           perc_alt ? 1.0f : p.get(Param::DrumPercType), rng, SR);

    // --- 7quater. CV I/O : entrées physiques vers la matrice ---------------
    // Les quatre entrées +/-5 V sont lues comme des commandes ordinaires par
    // l'ADC de la tranche, puis remises en bipolaire. Elles deviennent des
    // sources de patch comme les autres.
    const bool quantize_cv = sw::closed(hw::kTrancheCvio, 7);
    f.cv_in_a = cvio_math::input(p.get(Param::CvInRawA), p.get(Param::CvInGainA),
                                 sw::closed(hw::kTrancheCvio, 4), quantize_cv);
    f.cv_in_b = cvio_math::input(p.get(Param::CvInRawB), p.get(Param::CvInGainB),
                                 sw::closed(hw::kTrancheCvio, 5), quantize_cv);
    f.cv_in_c = cvio_math::input(p.get(Param::CvInRawC), p.get(Param::CvInGainC),
                                 sw::closed(hw::kTrancheCvio, 6), quantize_cv);
    f.cv_in_d = cvio_math::input(p.get(Param::CvInRawD), p.get(Param::CvInGainD),
                                 false, quantize_cv);

    // Les quatre premiers switches choisissent sortie unipolaire 0..5 V ou
    // bipolaire -5..+5 V. Les valeurs traversent des atomiques car la tâche
    // de commandes les lit sur l'autre cœur.
    cv_out_pending[0].store(cvio_math::output(R.resolve(DestinationId::CvOutSrcA, f, 0.0f),
        dsp::bipolar(p.get(Param::CvOutOffsetA)), sw::closed(hw::kTrancheCvio, 0)), std::memory_order_release);
    cv_out_pending[1].store(cvio_math::output(R.resolve(DestinationId::CvOutSrcB, f, 0.0f),
        dsp::bipolar(p.get(Param::CvOutOffsetB)), sw::closed(hw::kTrancheCvio, 1)), std::memory_order_release);
    cv_out_pending[2].store(cvio_math::output(R.resolve(DestinationId::CvOutSrcC, f, 0.0f),
        dsp::bipolar(p.get(Param::CvOutOffsetC)), sw::closed(hw::kTrancheCvio, 2)), std::memory_order_release);
    cv_out_pending[3].store(cvio_math::output(R.resolve(DestinationId::CvOutSrcD, f, 0.0f),
        dsp::bipolar(p.get(Param::CvOutOffsetD)), sw::closed(hw::kTrancheCvio, 3)), std::memory_order_release);

    // --- 7quinquies. LOOPER : les déclenchements partent en série ----------
    if (loop_rec.rising(R.resolve(DestinationId::LoopRecTrig, f, 0.0f)))
      looper_link::trigger(looper_link::Command::Record, loop_track());
    if (loop_play.rising(R.resolve(DestinationId::LoopPlayTrig, f, 0.0f)))
      looper_link::trigger(looper_link::Command::Play, loop_track());
    if (loop_dub.rising(R.resolve(DestinationId::LoopOverdubTrig, f, 0.0f)))
      looper_link::trigger(looper_link::Command::Overdub, loop_track());
    if (loop_clear.rising(R.resolve(DestinationId::LoopClearTrig, f, 0.0f)))
      looper_link::trigger(looper_link::Command::Clear, loop_track());

    // --- 8. mélangeur -------------------------------------------------------
    const float w1 = o1.selected(p.get(Param::Vco1Wave), SR);
    const float w2 = o2.selected(p.get(Param::Vco2Wave), SR);
    const float ring = ring_on ? w1 * w2 * p.get(Param::Vco2Ring) : 0.0f;

    const float mix_a = R.resolve(DestinationId::MixInputA, f, w1);
    const float mix_b = R.resolve(DestinationId::MixInputB, f, w2);
    const float mix_c = R.resolve(DestinationId::MixInputC, f, f.noise);

    // En paraphonique chaque oscillateur porte son enveloppe AVANT le
    // mélangeur ; sinon le VCA commun s'en charge en aval, comme avant.
    const float g1 = para ? ae : 1.0f;
    const float g2 = para ? ae2 : 1.0f;
    float src = mix_a * p.get(Param::MixVco1Level) * g1
              + mix_b * p.get(Param::MixVco2Level) * g2
              + mix_c * p.get(Param::NoiseLevel)
              + f.vco1_sub * p.get(Param::ExtLevel) * g1
              + ring * g1
              // Les percussions sont sommees par defaut : sans cable elles
              // s'entendent, avec un cable elles restent aussi disponibles
              // individuellement sur leurs jacks de sortie.
              + (f.kick_out + f.snare_out + f.hats_out + f.perc_out) * 0.8f;
    if (mono_mix) src *= 0.7f;   // compense la somme quand tout est cumulé
    f.mix_out = src;

    // --- 9. saturation puis filtre -----------------------------------------
    src = R.resolve(DestinationId::VcfAudioIn, f, src);

    const float drive_mod = R.resolve(DestinationId::VcfDriveMod, f, 0.0f);
    const float drive = dsp::clamp01(p.get(Param::Drive) + drive_mod * 0.25f);
    const float driven = std::tanh(src * (1.0f + 8.0f * drive));
    f.drive_out = driven;

    const float cutoff_mod = R.resolve(DestinationId::VcfCutoffMod, f, fe);
    const float res_mod = R.resolve(DestinationId::VcfResonanceMod, f, 0.0f);

    // Keytrack : le cutoff suit la hauteur jouée. Sans ça le filtre étouffe
    // l'aigu et laisse passer tout le grave, ce qui s'entend immédiatement.
    const float keytrack = p.get(Param::Keytrack) *
        (std::log2(std::max(20.0f, smooth_hz) / 110.0f) / 5.0f);
    const float lfo_filter = f.lfo1 * p.get(Param::Lfo1ToFilter) * 0.5f
                           + f.lfo2 * p.get(Param::Lfo2ToFilter) * 0.5f;
    const float cutoff_target = map_cutoff(
        p.get(Param::Cutoff) + keytrack + lfo_filter +
        cutoff_mod * p.get(Param::FilterEnvAmount) +
        f.velocity * p.get(Param::VelToVcf) * 0.3f);
    const float cutoff = cutoff_smooth.process(cutoff_target, 0.05f);
    const float resonance = dsp::clamp01(p.get(Param::Resonance) + 0.25f * res_mod);

    filter.process(driven, cutoff, resonance, SR);
    const float wet = filter.morph(morph_override >= 0.0f ? morph_override : p.get(Param::FilterMorph));
    f.vcf_out = wet;

    const float filter_mix = p.get(Param::FilterDryWet);
    const float post_filter = (1.0f - filter_mix) * driven + filter_mix * wet;

    // --- 10. tranche VCA ----------------------------------------------------
    const float vca_in = vca_audio_patched
        ? R.resolve(DestinationId::VcaAudioIn, f, post_filter) : post_filter;
    const float vca_cv = R.resolve(DestinationId::VcaCvIn, f, voice_env);
    const float gain_cv = R.resolve(DestinationId::VcaGainCv, f, 0.0f);
    float gain = dsp::clamp01(p.get(Param::VcaGain) + gain_cv * 0.5f) *
                 dsp::clamp01(p.get(Param::VcaOffset) +
                              vca_cv * p.get(Param::VcaCvAmount) + 1e-4f);
    // Réponse exponentielle : l'oreille perçoit le volume en décibels.
    if (vca_expo) gain = gain * gain;   // sinon réponse linéaire
    if (vca_drive) gain *= 1.8f;
    const float velocity_gain = 1.0f - p.get(Param::VelToVca) * (1.0f - f.velocity);
    const float vca = vca_bypass ? vca_in : vca_in * gain * velocity_gain;
    f.vca_out = vca;

    // --- 11. effets ---------------------------------------------------------
    const float fx_in = R.resolve(DestinationId::FxAudioIn, f, vca);

    const float time_mod = R.resolve(DestinationId::DelayTimeMod, f, 0.0f);
    const float fb_mod = R.resolve(DestinationId::DelayFeedbackMod, f, 0.0f);
    const float depth_mod = R.resolve(DestinationId::ChorusDepthMod, f, 0.0f);

    const float delay_s = 0.02f + dsp::clamp01(p.get(Param::DelayTime) + time_mod * 0.3f) * 0.7f;
    const float feedback = dsp::clamp01(p.get(Param::DelayFeedback) + fb_mod * 0.3f) * 0.92f;
    const float delayed = delay_line.read(delay_s * SR);
    delay_line.push(fx_in + delayed * feedback);

    const float ch_rate = 0.05f + p.get(Param::ChorusRate) * 6.0f;
    chorus_phase += ch_rate / SR;
    if (chorus_phase >= 1.0f) chorus_phase -= 1.0f;
    const float ch_depth = dsp::clamp01(p.get(Param::ChorusDepth) + depth_mod * 0.3f);
    const float ch_delay = (0.004f + 0.004f * ch_depth *
                            std::sin(2.0f * dsp::kPi * chorus_phase)) * SR;
    const float chorused = chorus_line.read(ch_delay);
    chorus_line.push(fx_in);

    const float fx_out = fx_bypass ? fx_in
        : (fx_in
           + delayed * p.get(Param::DelayMix) * p.get(Param::DelaySend)
           + chorused * p.get(Param::ChorusAmount) * p.get(Param::ChorusSend));
    f.fx_out = fx_out;

    const float sample = std::tanh(fx_out * p.get(Param::Master) * 0.9f) * 0.85f;

    telemetry::push_audio_taps({
        .vco1 = f.vco1_saw, .vco2 = f.vco2_saw, .source_mix = src,
        .drive = driven, .vcf = wet, .vca = vca, .fx = fx_out, .master = sample});

    const int16_t q = int16_t(std::clamp(sample, -1.0f, 1.0f) * 32767.0f);
    out[2 * i] = q; out[2 * i + 1] = q;
  }


}

void task(void*) {
  std::array<int16_t, hw::kBlockFrames * 2> buffer{};
  while (true) {
    render(buffer.data(), hw::kBlockFrames);
    size_t written = 0;
    i2s_channel_write(tx, buffer.data(), buffer.size() * sizeof(int16_t),
                      &written, portMAX_DELAY);
  }
}
}  // namespace

namespace audio {

void init() {
  delay_line.bind(delay_buf, kDelayMax);
  chorus_line.bind(chorus_buf, kChorusMax);

  i2s_chan_config_t chan = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
  chan.dma_desc_num = 8; chan.dma_frame_num = hw::kBlockFrames; chan.auto_clear = true;
  ESP_ERROR_CHECK(i2s_new_channel(&chan, &tx, nullptr));
  i2s_std_config_t cfg = {
    .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(hw::kSampleRate),
    .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(
        I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO),
    .gpio_cfg = {.mclk = I2S_GPIO_UNUSED, .bclk = hw::I2S_BCLK, .ws = hw::I2S_WS,
                 .dout = hw::I2S_DOUT, .din = I2S_GPIO_UNUSED,
                 .invert_flags = {false, false, false}}
  };
  ESP_ERROR_CHECK(i2s_channel_init_std_mode(tx, &cfg));
  ESP_ERROR_CHECK(i2s_channel_enable(tx));

  // Réglages de démarrage : la machine doit sortir un son exploitable dès la
  // mise sous tension, avant qu'un seul potentiomètre ait été lu.
  auto& p = synth::gParams;
  p.set(Param::Vco1Wave, .05f);  p.set(Param::MixVco1Level, .7f);
  p.set(Param::Vco2Wave, .45f);  p.set(Param::MixVco2Level, .45f);
  p.set(Param::Vco2Detune, .53f);
  p.set(Param::Cutoff, .45f);    p.set(Param::Resonance, .25f);
  p.set(Param::FilterEnvAmount, .35f); p.set(Param::FilterDryWet, 1.f);
  p.set(Param::FilterMorph, 0.f); p.set(Param::Keytrack, .3f);
  p.set(Param::VcfA, .01f); p.set(Param::VcfD, .25f);
  p.set(Param::VcfS, .2f);  p.set(Param::VcfR, .2f);
  p.set(Param::VcaA, .01f); p.set(Param::VcaD, .2f);
  p.set(Param::VcaS, .7f);  p.set(Param::VcaR, .25f);
  p.set(Param::VcaGain, 1.f); p.set(Param::VcaCvAmount, 1.f); p.set(Param::VcaOffset, 0.f);
  p.set(Param::Lfo1Rate, .25f); p.set(Param::Lfo2Rate, .15f);
  p.set(Param::RndRange, .5f);  p.set(Param::RndProbability, .8f);
  p.set(Param::UtilAttenA, .75f); p.set(Param::UtilAttenB, .75f);
  p.set(Param::UtilOffset, .5f);  p.set(Param::UtilCvMix, .5f);
  p.set(Param::DelayTime, .35f);  p.set(Param::DelayFeedback, .3f);
  p.set(Param::DelayMix, .25f);   p.set(Param::DelaySend, .5f);
  p.set(Param::ChorusRate, .2f);  p.set(Param::ChorusDepth, .4f);
  p.set(Param::ChorusAmount, .3f); p.set(Param::ChorusSend, .4f);
  p.set(Param::Master, .7f);

  ESP_LOGI(TAG, "Moteur audio prêt : %d sources de patch, %d destinations",
           hw::kPatchSources, hw::kPatchDestinations);
}

void start() { xTaskCreatePinnedToCore(task, "audio", 8192, nullptr, 24, nullptr, 0); }

void note_on(int note, float vel) {
  manual_freq.store(midi_to_hz(note), std::memory_order_relaxed);
  manual_velocity.store(vel, std::memory_order_relaxed);
  manual_gate.store(true, std::memory_order_relaxed);
  manual_active.store(true, std::memory_order_release);
}

void note_off() { manual_gate.store(false, std::memory_order_relaxed); }

// Rend la main au séquenceur après un jeu manuel.
void release_manual() { manual_active.store(false, std::memory_order_release); }

void copy_cv_outputs(float out[4]) {
  for (int i = 0; i < 4; ++i) out[i] = cv_out_pending[i].load(std::memory_order_acquire);
}

}  // namespace audio
