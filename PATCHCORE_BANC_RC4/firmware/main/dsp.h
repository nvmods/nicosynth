#pragma once
// Briques DSP élémentaires, sans allocation, utilisables depuis la tâche audio.
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace dsp {

constexpr float kPi = 3.14159265358979323846f;

inline float clamp01(float x) { return std::clamp(x, 0.0f, 1.0f); }
inline float bipolar(float x) { return x * 2.0f - 1.0f; }

// Générateur pseudo-aléatoire : xorshift32. `rand()` de la libc n'a rien à
// faire dans la boucle audio (verrou interne, coût variable).
struct Rng {
  uint32_t s = 0x2545F491u;
  uint32_t next_u32() {
    s ^= s << 13; s ^= s >> 17; s ^= s << 5;
    return s;
  }
  float unipolar() { return float(next_u32() >> 8) * (1.0f / 16777216.0f); }
  float bipolar_noise() { return unipolar() * 2.0f - 1.0f; }
};

struct OnePole {
  float y = 0.0f;
  float process(float x, float k) { y += (x - y) * k; return y; }
  void reset(float v = 0.0f) { y = v; }
};

// Détecteur de front sur un signal de gate analogique, avec hystérésis :
// un câble de patch peut porter de l'audio, il faut un seuil franc.
struct GateDetect {
  bool high = false;
  bool rising(float x) {
    if (!high && x > 0.6f) { high = true; return true; }
    if (high && x < 0.3f) high = false;
    return false;
  }
  bool state() const { return high; }
};


// Horloge de la tranche RHYTHM. Elle suit une horloge entrante, mesure sa
// période, puis applique au choix x2, /2 et un swing fixe. x2 et /2 actifs en
// même temps s'annulent volontairement et donnent x1.
struct RhythmClock {
  GateDetect input;
  float since_edge = 0.0f;
  float period = 0.0f;
  float pending = -1.0f;
  uint32_t input_edges = 0;
  uint32_t requested_events = 0;
  bool have_edge = false;

  void reset() {
    input.high = false;
    since_edge = 0.0f;
    period = 0.0f;
    pending = -1.0f;
    input_edges = 0;
    requested_events = 0;
    have_edge = false;
  }

  bool tick(float clock, bool multiply2, bool divide2, bool swing,
            float sample_rate) {
    bool fire = false;

    if (pending >= 0.0f) {
      pending -= 1.0f;
      if (pending <= 0.0f) {
        pending = -1.0f;
        fire = true;
      }
    }

    since_edge += 1.0f;
    if (!input.rising(clock)) return fire;

    if (have_edge && since_edge > 8.0f && since_edge < sample_rate * 8.0f)
      period = since_edge;
    have_edge = true;
    since_edge = 0.0f;

    // Les deux leviers ensemble correspondent à un rapport net de 1:1.
    if (multiply2 && divide2) { multiply2 = false; divide2 = false; }

    auto schedule = [&](float delay) {
      ++requested_events;
      if (delay <= 1.0f) fire = true;
      else pending = delay;
    };

    if (divide2) {
      const bool selected = (input_edges++ & 1u) == 0u;
      if (selected) {
        const bool late = swing && ((requested_events & 1u) != 0u);
        schedule(late && period > 1.0f ? period / 3.0f : 0.0f);
      }
      return fire;
    }

    if (multiply2) {
      // Le premier coup tombe sur le front maître. Le second est au milieu,
      // ou aux 2/3 de la période avec swing (rapport long/court 2:1).
      schedule(0.0f);
      if (period > 1.0f) pending = period * (swing ? (2.0f / 3.0f) : 0.5f);
      ++requested_events;
      ++input_edges;
      return fire;
    }

    const bool late = swing && ((requested_events & 1u) != 0u);
    schedule(late && period > 1.0f ? period / 6.0f : 0.0f);
    ++input_edges;
    return fire;
  }
};

struct Osc {
  float phase = 0.0f, freq = 110.0f, pw = 0.5f;
  float last_phase = 0.0f;

  // Retourne true si la phase a bouclé (utile pour le hard sync et le sub).
  bool advance(float sample_rate) {
    last_phase = phase;
    phase += freq / sample_rate;
    if (phase >= 1.0f) { phase -= 1.0f; return true; }
    return false;
  }
  void hard_sync() { phase = 0.0f; }

  // PolyBLEP : sans ça, une dent de scie à 48 kHz replie violemment dans
  // l'aigu. C'est audible dès le premier essai sur un VCO.
  static float blep(float t, float dt) {
    if (t < dt) { t /= dt; return t + t - t * t - 1.0f; }
    if (t > 1.0f - dt) { t = (t - 1.0f) / dt; return t * t + t + t + 1.0f; }
    return 0.0f;
  }
  float saw(float sample_rate) const {
    const float dt = freq / sample_rate;
    return (2.0f * phase - 1.0f) - blep(phase, dt);
  }
  float pulse(float sample_rate) const {
    const float dt = freq / sample_rate;
    float p = phase < pw ? 1.0f : -1.0f;
    p += blep(phase, dt);
    float t2 = phase - pw; if (t2 < 0.0f) t2 += 1.0f;
    p -= blep(t2, dt);
    return p;
  }
  float triangle() const { return 1.0f - 4.0f * std::fabs(phase - 0.5f); }

  float selected(float wave, float sample_rate) const {
    if (wave < 0.333f) return saw(sample_rate);
    if (wave < 0.666f) return pulse(sample_rate);
    return triangle();
  }
};

// Sous-octave : bascule à chaque bouclage de l'oscillateur maître.
struct SubOsc {
  bool flip = false;
  float tick(bool wrapped) { if (wrapped) flip = !flip; return flip ? 1.0f : -1.0f; }
};

struct ADSR {
  enum class State { Idle, Attack, Decay, Sustain, Release } state = State::Idle;
  float y = 0.0f;
  void gate(bool on) { state = on ? State::Attack : State::Release; }
  void retrigger() { state = State::Attack; }
  bool idle() const { return state == State::Idle; }

  float tick(float a, float d, float s, float r, float sample_rate, bool expo) {
    const float aa = 0.001f + a * a * 2.0f;
    const float dd = 0.005f + d * d * 3.0f;
    const float rr = 0.005f + r * r * 4.0f;
    switch (state) {
      case State::Attack:
        // Attaque exponentielle visant au-delà de 1 : sinon elle rampe
        // indéfiniment et le temps annoncé n'est jamais respecté.
        y += (expo ? (1.6f - y) : (1.0f - y)) / (aa * sample_rate);
        if (y > 0.999f) { y = 1.0f; state = State::Decay; }
        break;
      case State::Decay:
        y += (s - y) / (dd * sample_rate);
        if (std::fabs(y - s) < 1e-4f) { y = s; state = State::Sustain; }
        break;
      case State::Sustain: y = s; break;
      case State::Release:
        y += (0.0f - y) / (rr * sample_rate);
        if (y < 1e-5f) { y = 0.0f; state = State::Idle; }
        break;
      default: break;
    }
    return y;
  }
};

// Filtre d'état variable topology-preserving : sorties LP, BP et HP
// simultanées, ce qui permet le morphing continu du panneau VCF.
struct SVF {
  float ic1 = 0.0f, ic2 = 0.0f;
  float lp = 0.0f, bp = 0.0f, hp = 0.0f;

  void process(float x, float cutoff, float res, float sample_rate) {
    cutoff = std::clamp(cutoff, 20.0f, sample_rate * 0.45f);
    const float g = std::tan(kPi * cutoff / sample_rate);
    const float k = 2.0f - 1.9f * clamp01(res);
    const float a = 1.0f / (1.0f + k * g + g * g);
    hp = (x - ic2 - (k + g) * ic1) * a;
    const float v1 = g * hp;
    bp = v1 + ic1; ic1 = bp + v1;
    const float v2 = g * bp;
    lp = v2 + ic2; ic2 = lp + v2;
  }
  // morph 0 = passe-bas, 0,5 = passe-bande, 1 = passe-haut
  float morph(float m) const {
    m = clamp01(m);
    if (m < 0.5f) { const float t = m * 2.0f; return lp * (1.0f - t) + bp * t; }
    const float t = (m - 0.5f) * 2.0f;
    return bp * (1.0f - t) + hp * t;
  }
};

// Portamento / glissando à temps constant.
struct Slew {
  float y = 0.0f;
  float process(float target, float seconds, float sample_rate) {
    if (seconds <= 1e-4f) { y = target; return y; }
    const float step = 1.0f / (seconds * sample_rate);
    const float d = target - y;
    if (std::fabs(d) <= step) y = target; else y += (d > 0 ? step : -step);
    return y;
  }
};

// Ligne à retard à interpolation linéaire. Le tampon est fourni par
// l'appelant : aucune allocation dynamique dans le moteur audio.
struct DelayLine {
  float* buf = nullptr;
  int size = 0, write = 0;

  void bind(float* storage, int n) {
    buf = storage; size = n; write = 0;
    for (int i = 0; i < n; ++i) buf[i] = 0.0f;
  }
  void push(float x) { buf[write] = x; if (++write >= size) write = 0; }
  float read(float delay_samples) const {
    delay_samples = std::clamp(delay_samples, 1.0f, float(size - 2));
    float pos = float(write) - delay_samples;
    while (pos < 0.0f) pos += float(size);
    const int i0 = int(pos);
    const float frac = pos - float(i0);
    const int i1 = (i0 + 1) % size;
    return buf[i0] * (1.0f - frac) + buf[i1] * frac;
  }
};

// ---------------------------------------------------------------- percussion
// Enveloppe percussive : attaque quasi instantanée, décroissance exponentielle.
// Une ADSR complète serait inutilisable ici — on veut un seul paramètre.
struct Perc {
  float y = 0.0f;
  void trigger(float level = 1.0f) { y = level; }
  float tick(float decay_seconds, float sample_rate) {
    y -= y / std::max(1.0f, decay_seconds * sample_rate) * 6.0f;
    if (y < 1e-6f) y = 0.0f;
    return y;
  }
  bool active() const { return y > 1e-6f; }
};

// Grosse caisse : sinusoïde dont la hauteur chute très vite, plus un clic.
// C'est la recette de la TR-808 ; la 909 y ajoute une attaque plus dure.
struct Kick {
  float phase = 0.0f;
  Perc amp, pitch;
  float click = 0.0f;

  void trigger(float level = 1.0f) {
    amp.trigger(level); pitch.trigger(std::min(1.25f, level));
    click = level; phase = 0.0f;
  }

  float tick(float tune, float decay, float drive, bool mode909, float sample_rate) {
    const float base = 35.0f + tune * 60.0f;
    const float sweep = mode909 ? 5.0f : 3.0f;
    const float p = pitch.tick(mode909 ? 0.020f : 0.045f, sample_rate);
    const float hz = base * (1.0f + sweep * p);
    phase += hz / sample_rate;
    if (phase >= 1.0f) phase -= 1.0f;
    const float a = amp.tick(0.08f + decay * 1.2f, sample_rate);
    click -= click / (0.002f * sample_rate);
    if (click < 0.0f) click = 0.0f;
    const float body = std::sin(2.0f * kPi * phase) * a;
    return std::tanh((body + click * 0.6f) * (1.0f + drive * 6.0f));
  }
};

// Caisse claire : deux sinus désaccordés pour le corps, bruit filtré pour le
// timbre, deux enveloppes séparées. Snap dose l'un contre l'autre.
struct Snare {
  float p1 = 0.0f, p2 = 0.0f;
  Perc body, noise_env;
  SVF band;

  void trigger(float level = 1.0f) {
    body.trigger(level); noise_env.trigger(level);
  }

  float tick(float tune, float snap, float decay, bool bright, Rng& rng, float sample_rate) {
    const float f1 = 140.0f + tune * 180.0f;
    p1 += f1 / sample_rate;            if (p1 >= 1.0f) p1 -= 1.0f;
    p2 += (f1 * 1.47f) / sample_rate;  if (p2 >= 1.0f) p2 -= 1.0f;
    const float be = body.tick(0.04f + decay * 0.25f, sample_rate);
    const float ne = noise_env.tick(0.03f + decay * 0.45f, sample_rate);
    const float tone = (std::sin(2.0f * kPi * p1) + std::sin(2.0f * kPi * p2) * 0.7f) * be;
    band.process(rng.bipolar_noise(), bright ? 4500.0f : 2200.0f, 0.35f, sample_rate);
    return tone * (1.0f - snap) + band.bp * ne * snap * 2.0f;
  }
};

// Charleston : six carrés à rapports inharmoniques passés au passe-haut.
// C'est exactement le principe de la TR-808, et rien d'autre ne sonne pareil.
struct HiHat {
  static constexpr float kRatio[6] = {1.0f, 1.4471f, 1.6170f, 1.9265f, 2.5028f, 2.6637f};
  float phase[6] = {};
  Perc closed_env, open_env;
  SVF hp;

  void trigger(bool is_open, float level = 1.0f) {
    if (is_open) open_env.trigger(level);
    else closed_env.trigger(level);
  }
  void choke() { open_env.y *= 0.08f; }

  float tick(float tone, float closed_dec, float open_dec, float sample_rate) {
    const float base = 260.0f + tone * 340.0f;
    float sum = 0.0f;
    for (int i = 0; i < 6; ++i) {
      phase[i] += (base * kRatio[i]) / sample_rate;
      if (phase[i] >= 1.0f) phase[i] -= 1.0f;
      sum += phase[i] < 0.5f ? 1.0f : -1.0f;
    }
    const float closed = closed_env.tick(0.012f + closed_dec * 0.12f, sample_rate);
    const float open = open_env.tick(0.15f + open_dec * 1.4f, sample_rate);
    hp.process(sum / 6.0f, 6000.0f + tone * 3000.0f, 0.1f, sample_rate);
    return hp.hp * (closed + open);
  }
};

// Percussion auxiliaire : clap (salves de bruit rapprochées) ou cloche
// (deux carrés à 540 et 800 Hz), au choix.
struct Perc2 {
  Perc env, burst;
  SVF band;
  float p1 = 0.0f, p2 = 0.0f;
  int bursts = 0;
  float burst_timer = 0.0f;
  float burst_level = 1.0f;

  void trigger(float level = 1.0f) {
    env.trigger(level); burst.trigger(level); burst_level = level;
    bursts = 3; burst_timer = 0.0f;
  }

  float tick(float tone, float decay, float type, Rng& rng, float sample_rate) {
    if (type < 0.5f) {   // clap
      burst_timer += 1.0f;
      if (bursts > 0 && burst_timer > 0.009f * sample_rate) {
        burst.trigger(burst_level); --bursts; burst_timer = 0.0f;
      }
      const float tail = env.tick(0.08f + decay * 0.4f, sample_rate);
      const float b = burst.tick(0.004f, sample_rate);
      band.process(rng.bipolar_noise(), 900.0f + tone * 1600.0f, 0.55f, sample_rate);
      return band.bp * std::max(tail * 0.45f, b);
    }
    // cloche : deux carrés inharmoniques, passe-bande étroit
    p1 += (540.0f + tone * 260.0f) / sample_rate; if (p1 >= 1.0f) p1 -= 1.0f;
    p2 += (800.0f + tone * 380.0f) / sample_rate; if (p2 >= 1.0f) p2 -= 1.0f;
    const float e = env.tick(0.05f + decay * 0.5f, sample_rate);
    const float sq = ((p1 < 0.5f ? 1.0f : -1.0f) + (p2 < 0.5f ? 1.0f : -1.0f)) * 0.5f;
    band.process(sq, 2400.0f, 0.6f, sample_rate);
    return band.bp * e;
  }
};

// ------------------------------------------------------------- rythme euclidien
// Répartit k impulsions aussi régulièrement que possible sur n pas. C'est
// l'algorithme de Bjorklund, ramené à son expression la plus courte : le pas i
// est actif si (i*k) mod n < k.
inline bool euclid(int step, int length, int fill, int rotate) {
  if (length <= 0 || fill <= 0) return false;
  const int i = ((step - rotate) % length + length) % length;
  return ((i * fill) % length) < fill;
}

}  // namespace dsp
