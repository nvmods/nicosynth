#pragma once
#include <cstdint>

namespace sequencer {

// Séquenceur 16 pas, cadencé à l'échantillon depuis la tâche audio.
//
// Pourquoi à l'échantillon : l'implémentation précédente appelait vTaskDelay()
// entre deux pas. Le tick FreeRTOS vaut 1 ms, donc à 180 BPM en doubles-croches
// (83 ms par pas) le jitter dépassait 1 %, audible sur des notes courtes.
// Ici l'horloge est un accumulateur de phase dans render().
//
// Chaque pas a un mode, choisi en pressant son poussoir (cycle) :
//   Off -> On -> Accent -> Slide -> Off
//
// Sorties : une tête de lecture principale (CV / Gate / Accent / Clock) et une
// seconde tête décalée d'une demi-longueur (CV 2 / Gate 2), qui donne un canon
// à deux voix sur le même motif. Ce n'est pas un second motif indépendant :
// il faudrait seize potentiomètres de plus.

constexpr int kSteps = 16;

enum class StepMode : uint8_t { Off = 0, On = 1, Accent = 2, Slide = 3 };

struct Out {
  float cv = 0.0f;
  float gate = 0.0f;
  float accent = 0.0f;
  float clock = 0.0f;
  float cv2 = 0.0f;
  float gate2 = 0.0f;
  float frequency = 110.0f;   // tête principale en Hz, glissando déjà appliqué
  float frequency2 = 110.0f;  // seconde tête en Hz (voix 2 en mode paraphonique)
  float velocity = 1.0f;
  bool note_start = false;
  bool note_end = false;
};

void init();
void start();

// Appelé une fois par échantillon depuis la tâche audio.
//   ext_clock  : valeur du câble branché sur CLOCK IN (0 si aucun)
//   clocked    : vrai si un câble est effectivement branché sur CLOCK IN
//   ext_reset  : valeur du câble branché sur RESET IN
//   transpose  : transposition de la tête principale (-1..1)
//   transpose2 : transposition de la seconde tête
Out tick(float ext_clock, bool clocked, float ext_reset,
         float transpose, float transpose2);

struct Snapshot {
  uint8_t step;
  uint8_t step2;
  float bpm;
  bool running;
};
Snapshot snapshot();
void set_running(bool running);
void toggle_running();
void reset_position();
StepMode step_mode(int index);
void set_step_mode(int index, StepMode mode);
void cycle_step_mode(int index);

// Mode paraphonique : VCO 2 suit la seconde tête de lecture et reçoit sa propre
// enveloppe d'amplitude, déclenchée par Gate 2. Filtre et effets restent
// communs — ce n'est pas une seconde voix complète, mais deux lignes
// mélodiques distinctes s'entendent réellement. Bascule par la touche F1.
bool paraphonic();
void toggle_paraphonic();

}  // namespace sequencer
