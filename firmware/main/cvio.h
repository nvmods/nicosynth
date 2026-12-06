#pragma once

// Tranche CV I/O : interface +/-5 V avec le monde Eurorack.
//
// Quatre sorties et quatre entrées de tension RÉELLES. Ces jacks-là sont
// volontairement HORS de la matrice de patch : ils portent une tension
// analogique, donc les 74HCS165 ne peuvent pas les lire. Le routage se fait
// autrement, et c'est cohérent avec le reste de la machine :
//
//   - ce qui PART sur un jack CV OUT est choisi par une destination de patch
//     ordinaire (CvOutSrcA..D) : on y branche n'importe quelle source interne ;
//   - ce qui ARRIVE sur un jack CV IN devient une source de patch ordinaire
//     (CvInA..D, identifiants 33 à 36), utilisable partout ailleurs.
//
// Les entrées passent par un ampli-op de mise à l'échelle puis par des canaux
// MUX libres de la tranche : le MCP3208 est déjà présent, aucun convertisseur
// supplémentaire n'est ajouté.
//
// Les sorties utilisent deux MCP4822 sur le bus SPI2, dont les /CS viennent de
// bits libres du registre auxiliaire. Aucun GPIO supplémentaire : il n'en
// restait aucun.
namespace cvio {

void init();

// Écrit les quatre tensions de sortie. Appelé par la tâche des commandes :
// le choix du /CS passe par la chaîne 595, donc jamais depuis l'audio.
void set_outputs(const float values[4]);

}  // namespace cvio
