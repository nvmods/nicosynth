#include "loop_engine.h"
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstring>

namespace {
using loop_engine::Controls;
using loop_engine::Snapshot;
using loop_engine::State;
constexpr int kTracks = loop_engine::kTracks;

int16_t* buffer = nullptr;
int capacity = 0;
int loop_len = 0;
double phase = 0.0;
int pending_len_audio = 0;
int free_record_track = -1;
int free_record_count = 0;
State states[kTracks] = {State::Empty, State::Empty, State::Empty, State::Empty};
Controls controls{};

std::atomic<int> requested_len{0};
std::atomic<uint32_t> command_mailbox{0};
std::atomic<bool> save_request{false};
std::atomic<uint8_t> public_state[kTracks];
std::atomic<int> public_position{0};
std::atomic<int> public_length{0};
std::atomic<uint32_t> control_bits[8];
std::atomic<uint8_t> control_flags{0};

uint32_t bits(float v) { uint32_t b; std::memcpy(&b, &v, sizeof(b)); return b; }
float from_bits(uint32_t b) { float v; std::memcpy(&v, &b, sizeof(v)); return v; }
int16_t* track_data(int t) { return buffer + std::size_t(t) * std::size_t(capacity); }
int16_t sat(int32_t v) { return int16_t(std::clamp(v, -32768, 32767)); }

void publish() {
  const int pos = loop_len > 0 ? int(phase) % loop_len : free_record_count;
  public_position.store(pos, std::memory_order_release);
  public_length.store(loop_len, std::memory_order_release);
  for (int t = 0; t < kTracks; ++t)
    public_state[t].store(uint8_t(states[t]), std::memory_order_release);
}

void load_controls() {
  for (int i = 0; i < kTracks; ++i)
    controls.levels[i] = std::clamp(from_bits(control_bits[i].load(std::memory_order_acquire)), 0.f, 1.5f);
  controls.input_gain = std::clamp(from_bits(control_bits[4].load(std::memory_order_acquire)), 0.f, 2.f);
  controls.fade = std::clamp(from_bits(control_bits[5].load(std::memory_order_acquire)), 0.f, 1.f);
  controls.speed = std::clamp(from_bits(control_bits[6].load(std::memory_order_acquire)), 0.5f, 2.f);
  const uint8_t flags = control_flags.load(std::memory_order_acquire);
  controls.sync = flags & 1;
  controls.reverse = flags & 2;
  controls.half_speed = flags & 4;
}

float read_linear(const int16_t* data, double p) {
  if (loop_len <= 0) return 0.f;
  while (p < 0.0) p += loop_len;
  while (p >= loop_len) p -= loop_len;
  const int i0 = int(p);
  const int i1 = (i0 + 1) % loop_len;
  const float frac = float(p - i0);
  float value = float(data[i0]) + (float(data[i1]) - float(data[i0])) * frac;

  const int max_fade = std::min(loop_engine::kSampleRate / 20, std::max(0, loop_len / 10));
  const int fade_n = int(controls.fade * max_fade);
  if (fade_n > 1 && p >= loop_len - fade_n) {
    const float a = float((p - (loop_len - fade_n)) / fade_n);
    const double start_p = p - (loop_len - fade_n);
    const int s0 = int(start_p) % loop_len;
    const int s1 = (s0 + 1) % loop_len;
    const float sf = float(start_p - int(start_p));
    const float start_value = float(data[s0]) + (float(data[s1]) - float(data[s0])) * sf;
    value = value * (1.f - a) + start_value * a;
  }
  return value;
}

void finalize_free_record() {
  if (free_record_track < 0) return;
  loop_len = std::clamp(free_record_count, 1, capacity);
  states[free_record_track] = State::Playing;
  free_record_track = -1;
  free_record_count = 0;
  phase = 0.0;
}

void apply_command(int track, uint8_t code) {
  if (track < 0 || track >= kTracks) return;
  switch (code) {
    case 0: // stop
      if (free_record_track == track) finalize_free_record();
      states[track] = states[track] == State::Empty ? State::Empty : State::Stopped;
      break;
    case 1: // record ; un second appui termine un enregistrement libre
      if (free_record_track == track && states[track] == State::Recording) {
        finalize_free_record();
        break;
      }
      pending_len_audio = requested_len.load(std::memory_order_acquire);
      if (loop_len == 0 && pending_len_audio == 0) {
        std::memset(track_data(track), 0, std::size_t(capacity) * sizeof(int16_t));
        free_record_track = track;
        free_record_count = 0;
        states[track] = State::Recording;
        phase = 0.0;
      } else {
        if (loop_len == 0) loop_len = std::clamp(pending_len_audio, 1, capacity);
        std::memset(track_data(track), 0, std::size_t(loop_len) * sizeof(int16_t));
        states[track] = State::Recording;
        phase = 0.0;
      }
      break;
    case 2:
      if (loop_len > 0 && states[track] != State::Empty) states[track] = State::Playing;
      break;
    case 3:
      if (loop_len > 0 && states[track] != State::Empty) states[track] = State::Overdubbing;
      break;
    case 4:
      std::memset(track_data(track), 0, std::size_t(capacity) * sizeof(int16_t));
      states[track] = State::Empty;
      if (free_record_track == track) { free_record_track = -1; free_record_count = 0; }
      break;
    case 5:
      save_request.store(true, std::memory_order_release);
      break;
    default: break;
  }
}

void consume_commands() {
  uint32_t packed = command_mailbox.exchange(0, std::memory_order_acq_rel);
  for (int track = 0; track < kTracks; ++track) {
    const uint8_t nibble = uint8_t((packed >> (track * 4)) & 0x0f);
    if (nibble) apply_command(track, uint8_t(nibble - 1));
  }
}
}  // namespace

namespace loop_engine {

void init(int16_t* storage, int samples_per_track) {
  buffer = storage;
  capacity = std::max(1, samples_per_track);
  loop_len = 0; phase = 0.0; pending_len_audio = 0;
  free_record_track = -1; free_record_count = 0;
  std::memset(buffer, 0, std::size_t(capacity) * kTracks * sizeof(int16_t));
  for (int t = 0; t < kTracks; ++t) {
    states[t] = State::Empty;
    public_state[t].store(uint8_t(State::Empty));
    control_bits[t].store(bits(1.f));
  }
  control_bits[4].store(bits(1.f));
  control_bits[5].store(bits(0.f));
  control_bits[6].store(bits(1.f));
  control_bits[7].store(0);
  control_flags.store(0);
  requested_len.store(0); command_mailbox.store(0); save_request.store(false);
  publish();
}

void set_loop_length(int samples) { requested_len.store(std::clamp(samples, 0, capacity)); }

void set_transport(float bpm, int steps, bool running) {
  if (!running || bpm < 1.f || steps <= 0) { set_loop_length(0); return; }
  const float seconds = float(steps) * 60.f / (bpm * 4.f);
  set_loop_length(int(seconds * float(kSampleRate)));
}

void set_controls(const Controls& c) {
  for (int i = 0; i < kTracks; ++i) control_bits[i].store(bits(c.levels[i]), std::memory_order_release);
  control_bits[4].store(bits(c.input_gain), std::memory_order_release);
  control_bits[5].store(bits(c.fade), std::memory_order_release);
  control_bits[6].store(bits(c.speed), std::memory_order_release);
  control_flags.store(uint8_t((c.sync ? 1 : 0) | (c.reverse ? 2 : 0) | (c.half_speed ? 4 : 0)),
                      std::memory_order_release);
}

void command(int track, uint8_t code) {
  if (track < 0 || track >= kTracks || code > 14) return;
  const uint32_t mask = 0x0fu << (track * 4);
  uint32_t expected = command_mailbox.load(std::memory_order_relaxed);
  uint32_t desired;
  do {
    desired = (expected & ~mask) | (uint32_t(code + 1) << (track * 4));
  } while (!command_mailbox.compare_exchange_weak(expected, desired,
                                                   std::memory_order_release,
                                                   std::memory_order_relaxed));
}

State state(int track) {
  return track >= 0 && track < kTracks
      ? State(public_state[track].load(std::memory_order_acquire)) : State::Empty;
}
int position() { return public_position.load(std::memory_order_acquire); }
int length() { return public_length.load(std::memory_order_acquire); }

Snapshot snapshot() {
  Snapshot s{};
  for (int t = 0; t < kTracks; ++t) s.states[t] = state(t);
  s.position = position(); s.length = length();
  for (int i = 0; i < kTracks; ++i) s.controls.levels[i] = from_bits(control_bits[i].load());
  s.controls.input_gain = from_bits(control_bits[4].load());
  s.controls.fade = from_bits(control_bits[5].load());
  s.controls.speed = from_bits(control_bits[6].load());
  const uint8_t f = control_flags.load();
  s.controls.sync = f & 1; s.controls.reverse = f & 2; s.controls.half_speed = f & 4;
  s.save_pending = save_request.load();
  return s;
}

bool take_save_request() { return save_request.exchange(false, std::memory_order_acq_rel); }

int16_t tick(int16_t input) {
  consume_commands();
  load_controls();
  const int16_t captured = sat(int32_t(float(input) * controls.input_gain));

  if (free_record_track >= 0) {
    track_data(free_record_track)[free_record_count++] = captured;
    if (free_record_count >= capacity) finalize_free_record();
    publish();
    return 0; // le sec est déjà mélangé ailleurs
  }
  if (loop_len <= 0) { publish(); return 0; }

  bool writing = false;
  for (int t = 0; t < kTracks; ++t)
    writing = writing || states[t] == State::Recording || states[t] == State::Overdubbing;

  int32_t out = 0;
  const int write_index = std::clamp(int(phase), 0, loop_len - 1);
  for (int t = 0; t < kTracks; ++t) {
    int16_t* data = track_data(t);
    const float previous = read_linear(data, phase);
    if (states[t] == State::Playing || states[t] == State::Overdubbing)
      out += int32_t(previous * controls.levels[t]);
    if (states[t] == State::Recording) {
      data[write_index] = captured;
      // volontairement aucun retour de l'entrée fraîche dans la sortie boucle
    } else if (states[t] == State::Overdubbing) {
      data[write_index] = sat(int32_t(data[write_index]) + captured);
      // sortie = ancien contenu, pas ancien+entrée : le sec existe déjà ailleurs
    }
  }

  double step = writing ? 1.0 : double(controls.speed) * (controls.half_speed ? 0.5 : 1.0);
  if (!writing && controls.reverse) step = -step;
  phase += step;
  bool wrapped = false;
  while (phase >= loop_len) { phase -= loop_len; wrapped = true; }
  while (phase < 0.0) { phase += loop_len; wrapped = true; }
  if (wrapped) {
    for (int t = 0; t < kTracks; ++t)
      if (states[t] == State::Recording) states[t] = State::Playing;
  }
  publish();
  return sat(out);
}

}  // namespace loop_engine
