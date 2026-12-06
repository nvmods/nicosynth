# NicoSynth / PATCHCORE — RC4.2 MIDI

Synthétiseur pseudo-analogique modulaire : conception électronique RC4 (13 modèles de PCB, 49 cartes pour la machine), firmware ESP32-S3, looper RP2350 et jumeau numérique RC4.2 jouable au clavier MIDI. Le matériel reste **candidat NON LIBÉRÉ POUR FABRICATION**.

## Jouer dès maintenant

Python 3 et Chrome ou Edge. Brancher le clavier USB, lancer `LANCER_JUMEAU_WINDOWS.bat` (Windows), `bash LANCER_JUMEAU_MAC.command` (macOS) ou `sh lancer_jumeau_linux.sh` (Linux). Puis CONNECTER MIDI et charger un preset clavier. Le jumeau est local et ne nécessite aucun compte.

- [Guide de démarrage MIDI](DEMARRAGE.md)
- [Documentation et sources du jumeau](jumeau_numerique/README.md)
- [Audit de fidélité RC4.1](docs/AUDIT_JUMEAU_RC4_1.md)

Le mode DSP RC4 est la référence théorique ; le profil expressif anticipe des fonctionnalités non implémentées sur l'ESP32. Le clavier physique, le navigateur, le filtre SSI2164 et le looper réel restent à qualifier. Les fichiers web à la racine sont des miroirs pour les anciennes URL ; modifier `jumeau_numerique/` en priorité.

## Projet électronique

| Dossier | Contenu |
|---|---|
| `kicad/` | 13 designs actifs, schémas, routages candidats et bibliothèques |
| `firmware/` | Firmware de production ESP32-S3, RC4 |
| `looper_rp2350/` | Firmware looper |
| `sunton_analyzer/` | Analyseur écran Sunton |
| `bom/`, `docs/`, `csv/` | Nomenclatures, affectations et câblage |
| `faces_avant/` | Références fonctionnelles de façade, pas gabarits définitifs |
| `generateurs/`, `tests/`, `rapports/` | Génération et contrôles |
| `PATCHCORE_BANC_RC4/` | Banc minimal de 15 PCB, firmware et profils spécifiques |
| `PATCHCORE_RC4_PANELS/` | Panneaux 2 couches et 4 couches, attaches, contrôles et export |
| `archive_rc3/`, `legacy_*`, `kicad_legacy_*` | Historique, non fabricable |

- [Conception et réserves RC4](docs/README_CONCEPTION_RC4.md)
- [Banc de qualification](PATCHCORE_BANC_RC4/README.md)
- [Panneaux pour devis](PATCHCORE_RC4_PANELS/README.md)

## Tests du jumeau (Node.js, g++, bash)

```sh
node jumeau_numerique/test_dsp_node.js
node jumeau_numerique/tests_host/keyboard.js
node jumeau_numerique/tests_host/check_contract.js
node jumeau_numerique/tests_host/compare.js
```

Les tests hôte ne sont ni une compilation cible, ni une validation électrique. Aucun Gerber libéré : ERC/DRC natifs KiCad, vérification des empreintes, zones de cuivre, mécanique et essais physiques restent nécessaires. Le firmware embarqué est RC4, non RC4.2 MIDI. Les deux panneaux doivent être régénérés si les PCB sources changent.
