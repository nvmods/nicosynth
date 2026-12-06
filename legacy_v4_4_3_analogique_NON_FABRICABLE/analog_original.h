#pragma once
#include <cstdint>

// Étage analogique en sortie du DAC audio.
//
// Le PCM5102A attaque un filtre à variable d'état 3 pôles construit autour d'un
// SSI2164 — c'est le circuit de référence du fabricant (figure 12 de la fiche
// technique), qui utilise ses quatre cellules de gain : trois intégrateurs et
// un amortissement.
//
// Deux tensions de commande suffisent, produites par un MCP4822 :
//   F (fréquence de coupure) : 0 à 2,048 V couvre environ 22 Hz à 22 kHz
//   Q (résonance)            : 0 V = amortissement maximal, 1,75 V = auto-oscillation
//
// La constante du SSI2164 est de -33 mV/dB : la réponse est exponentielle par
// construction, donc linéaire en octaves. Aucun convertisseur exponentiel
// externe, aucun réglage, et c'est précisément l'intérêt du 2164 sur un OTA.
//
// La sortie du DAC de CV attaque directement le port de commande, que la fiche
// technique autorise à piloter depuis un DAC à sortie tension et basse
// impédance. L'impédance d'entrée du port n'est que de 10 kOhm : rien ne doit
// être inséré en série.
namespace analog {

enum class Mode : uint8_t {
  Bypass = 0,   // le filtre numérique travaille seul, l'étage est court-circuité
  Lp3 = 1,      // passe-bas 3 pôles, 18 dB/octave
  Bp2 = 2,      // passe-bande 2 pôles
  Hp3 = 3,      // passe-haut 3 pôles
};

void init();

// Appelé depuis la tâche audio, une fois par bloc (~750 Hz). Les valeurs sont
// normalisées 0..1 ; la conversion vers les plages du SSI2164 est faite ici.
void set_cv(float cutoff, float resonance);

// Appelé depuis la tâche des commandes : passe par la chaîne 595, donc jamais
// depuis la tâche audio, sous peine de course sur le registre à décalage.
void set_mode(Mode mode);

// Lit les interrupteurs de la tranche VCF et applique le mode correspondant.
// À appeler depuis la tâche des commandes uniquement.
void refresh_mode_from_switches();
Mode mode();
bool engaged();   // vrai si l'étage analogique est dans le chemin audio

}  // namespace analog
