#pragma once
#include <cstdint>

namespace loop_engine {

constexpr int kTracks = 4;
constexpr int kSampleRate = 48000;

enum class State : uint8_t { Empty, Recording, Playing, Overdubbing, Stopped };

struct Controls {
  float levels[kTracks] = {1.f, 1.f, 1.f, 1.f};
  float input_gain = 1.f;   // 0..2
  float fade = 0.f;         // 0..1, jusqu'à 50 ms / 10 % de la boucle
  float speed = 1.f;        // 0.5..2.0
  bool sync = false;
  bool reverse = false;
  bool half_speed = false;
};

struct Snapshot {
  State states[kTracks];
  int position;
  int length;
  Controls controls;
  bool save_pending;
};

void init(int16_t* storage, int samples_per_track);
void set_loop_length(int samples);
void set_transport(float bpm, int steps, bool running);
void set_controls(const Controls& controls);

// Les appels provenant du cœur interface ne modifient pas directement l'état
// audio. Ils alimentent une boîte aux lettres atomique consommée dans tick().
void command(int track, uint8_t code);

State state(int track);
int position();
int length();
Snapshot snapshot();
bool take_save_request();

// Renvoie uniquement les boucles. Le signal sec reste sur son chemin analogique
// séparé et n'est donc jamais doublé à l'enregistrement ou à l'overdub.
int16_t tick(int16_t input);

}  // namespace loop_engine
