#pragma once
#include <cstddef>

namespace audio {
void init();
void start();
void note_on(int midi_note, float velocity = 1.0f);
void note_off();
// Redonne la main au séquenceur après un jeu manuel.
void release_manual();

// Dernières tensions calculées pour les sorties CV physiques. Lues par la
// tâche des commandes, qui seule a le droit de toucher la chaîne 595.
void copy_cv_outputs(float out[4]);
}
