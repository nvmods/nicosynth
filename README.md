# NicoSynth — Eurorack

**Point d'entrée unique du projet actuel.** Synthétiseur modulaire compatible Eurorack, piloté par clavier MIDI via MIDI-to-CV externe. Les fichiers restent des **candidats NON QUALIFIÉS / NON LIBÉRÉS POUR FABRICATION**.

## Où travailler ?

| Besoin | Dossier / fichier à utiliser |
|---|---|
| Démarrer, générer les panneaux, retrouver les résultats | [DEMARRAGE.md](DEMARRAGE.md) |
| Sources électroniques du catalogue | [eurorack/R02/modules/](eurorack/R02/modules/) |
| Panneaux P00/P01/P02 et schémas regroupés | [eurorack/R02/panel_R03/](eurorack/R02/panel_R03/) |
| Alimentation hybride et bus NS-BUS12, futur P03 | [eurorack/R02/power_R03/](eurorack/R02/power_R03/) |
| Import DipTrace puis export EAGLE 7.7 | [eurorack/R02/CONVERSION_DIPTRACE.md](eurorack/R02/CONVERSION_DIPTRACE.md) |
| Documentation et état de qualification | [eurorack/R02/README.md](eurorack/R02/README.md) |
| Jumeau numérique : jeu USB-MIDI, presets et essais de timbre (RC4) | [jumeau_numerique/](jumeau_numerique/README.md) |
| Module Performance R01 — assistant de jeu (candidat) | [NS_PERFORMANCE](eurorack/R02/modules/NS_PERFORMANCE/README.md) |
| Archives et ressources tierces | [eurorack/references/](eurorack/references/) |

Les résultats locaux (panneaux, schémas, audits, conversions) doivent aller dans `travail/`, ignoré par Git. Ce ne sont pas des sources de conception. Les fichiers `build_*` antérieurs ne sont pas automatiquement supprimés.

## Commande prévue (après qualification)

- P00 STOCK : 13 PCB distincts / 12 modules, 5 panneaux = 65 PCB.
- P03 POWER : PSU hybride + busboard, 5 panneaux = 10 PCB ; **bloqué : routage PSU non terminé**.
- P01 ESSENTIELS (9 PCB) et P02 SPÉCIALISÉS (4 PCB) : alternatives de réassort de P00, pas des achats obligatoires.
- Façades mécaniques séparées ; les deux cartes de l'ADSR restent ensemble. Alimentation portable 19–20 V / 90 W et MIDI-to-CV externes.

## Historique conservé

Le projet matériel PatchCore RC4/RC5 et l'import massif R01 ne sont plus les sources actives de la conception Eurorack. Le jumeau logiciel RC4.2 est de nouveau accessible dans `jumeau_numerique/` comme banc d'essai indépendant au clavier USB-MIDI (pas comme modèle qualifié du catalogue R02). Tous les fichiers d'avant le nettoyage sont conservés sans modification dans [archive/pre-nettoyage-2026-12-13](https://github.com/nvmods/nicosynth/tree/archive/pre-nettoyage-2026-12-13), commit `6edb46836024080b99023d4c755ea964812ea24d`. Aucun historique Git réécrit. [Documentation PatchCore et jumeau MIDI](https://github.com/nvmods/nicosynth/tree/archive/pre-nettoyage-2026-12-13/README.md). Le jumeau RC4 n'est pas un modèle validé du matériel Eurorack actuel.

R01/NS03_LINE, encore utilisé, a été déplacé intact dans le catalogue actif R02. Les inventaires de provenance R01 sont conservés dans R02 ; les archives tierces complètes restent accessibles dans la branche archive avec leurs licences.
