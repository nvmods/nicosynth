# Validation R01 (18/12/2026)

| Test | Résultat |
|--|--|
| C++17 natif, -Wall -Wextra -Werror -pedantic | PASS |
| Notes, quantification, latch, clock/reset, CC→DAC et panic | PASS |
| C++ ↔ JS : 96 768 pas, comparaison pitch/rest, swing, gate | PASS |
| 10 tests MIDI / DSP RC4 existants | PASS |
| Contrat RC4 : 36 sources, 57 destinations, 2052 combinaisons | PASS (avec fichiers de l'archive historique) |
| 2 presets électro vintage | PASS |
| Chromium / WebAudio | NON EXÉCUTÉ : binaire navigateur absent de l'environnement |
| ESP-IDF build/cible ESP32-S3 | NON EXÉCUTÉ : toolchain IDF absente |
| KiCad 10.0.8 : schémas ERC | 0 violation main, 0 front (pins génériques passives) |
| CSV ↔ netlist SCH ↔ PCB | PASS : 213 broches main, 75 front, connecteur 32 broches concordant |
| DRC carte principale | BLOQUANT : 43 violations + 159 connexions non routées |
| DRC façade | BLOQUANT : 5 violations + 63 connexions non routées |
| USB Host, mesures CV/Gate, montage, synchro et jitter réels | NON TESTÉS |

## Feuille de recette avant fabrication
1. Compiler ESP-IDF 5.4, corriger les éventuels écarts API, flasher par UART0; vérifier absence de notes bloquées avec note-on/note-off, déconnexion et surcourant USB. Essayer clavier et Launchpad individuellement; vérifier mapping et consommation USB.
2. Sur établi, limiter courant des rails; tester zéro, 25/50/75/100% des CC sur les 4 CV (à vide et en charge 100k), vérifier niveaux et durée CLOCK/RESET et émission MIDI DIN (31 250 bauds).
3. Revue des composants, brochages, protection ESD/surtensions, charge USB, alimentation, protection sorties, gain/offset CV, connecteurs, placement et façade.
4. Router intégralement, définir stack-up et règles réelles fabricant, contrôler les voies USB, plans, antenne et dissipation; supprimer toutes erreurs DRC, comparer netlist finale.
5. Intégrer au catalogue panel R03 seulement après validation mécanique et fonctionnelle. **Ne pas commander les PCB R01 actuels.**


## Variante protoboard R02-PB PWM (19/12/2026)

| Test | Résultat |
|--|--|
| Générateur : 63 éléments, 216 positions, 54 nets, 145 fils + 4 rails | PASS : connectivité logique, absence de collision de pastilles |
| CSV : 4 filtres RC, rappels 100k, GPIO, entrées MCP6004 | PASS |
| Modèle RC idéal 19 kHz | ~1,94 mV crête-à-crête après gain, ~5,87 ms à 1 % (non mesuré) |
| Backend PWM C++ avec API GPIO/LEDC simulée | PASS : init zéro, mapping, saturation, erreur/retry, retour à zéro |
| Tests moteur R01 et parité C++ / JS | PASS (96 768 pas) |
| ESP-IDF cible / flash / PWM réel / mesure CV / USB réel | NON EXÉCUTÉS, SDK absent |

Moteur et PCB R01 préservés, aucune modification au jumeau. Le build cible avec `-D NS_PERFORMANCE_PWM_CV=ON` reste à valider avant le premier essai. Voir `protoboard/README.md`.
