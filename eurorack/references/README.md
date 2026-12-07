# Bibliothèque de référence Eurorack — 2026-12-07

Archives originales séparées de la conception NicoSynth. Ne pas fabriquer ni intégrer sans audit. Les copies binaires et sources importées ont été comparées à leur SHA Git d'origine. Ne pas confondre présence d'un schéma avec validation électrique ou licence de dérivé.

## Récupéré dans Git
- [Erica Synths legacy](erica_legacy/README.md) : huit ZIP originaux (VCO3, Polivoks VCF, Dual VCA, Envelope, MIDI-CV, Mixer, Modulator, Output). CC BY-SA 3.0. Les quatre autres archives (BBD, Bassline, Delay, Swamp) restent accessibles dans https://github.com/erica-synths/diy-eurorack .
- [EuroPi](europi/README.md) : schéma traversant PDF, schéma CMS KiCad, BOM des deux versions, licence matériel CERN-OHL-S v2. Sources complètes du projet : https://github.com/Allen-Synthesis/EuroPi . Firmware non importé.
- [MOD1](mod1/ATTRIBUTION.md) : image de schéma originale HAGIWO/Modulove + README et LICENSE. Incohérence de déclaration MIT/CC0, à résoudre avant dérivé. Firmware et Gerber non importés.

## HAGIWO — références prioritaires à consulter (pas de copie locale des articles)
Catalogue original : https://note.com/solder_state/n/n54e016f19c94?hl=en
| Module | Original | Analyse à faire |
|---|---|---|
| MIDI/CV rev2 #92 | https://note.com/solder_state/n/nba23455f36c1 | TRS type A, 2 CV/8 Gate, ajouter USB host si nécessaire; étalonnage |
| MIDI/CV #11 | https://note.com/solder_state/n/n17e028497eba | Comparer ancien DAC |
| VCO RP2040 #53 | https://note.com/solder_state/n/nca6a1dec3921 | PWM, sortie 5Vpp et CV 0..5V; adapter à notre contrat 10Vpp et pitch |
| 2OSC #18 | https://note.com/solder_state/n/n71c67b5aaeca | Mozzi, pitch |
| FM #19 | https://note.com/solder_state/n/n88317851a4c7 | Mozzi, PWM |
| VCF SSI2144 #93 | https://note.com/solder_state/n/n5c107f45abf8 | LP 4 pôles, 10Vpp, perte de niveau à forte résonance |
| VCF V2044 #26 | https://note.com/solder_state/n/n0fabdc23fe1e | Comparaison filtre |
| Dual VCA LM13700 #36 | https://note.com/solder_state/n/n3357199504d8 | CV utile 0..5V; adapter enveloppe Nico 0..8V |
| Dual VCA V2164 #55 | https://note.com/solder_state/n/nd82c027d0597 | Réponse variable |
| Dual EG #46 | https://note.com/solder_state/n/n6fb73eb1d8b8 | Courbes, code et PCB à étudier |
| Clock sync LFO #12 | https://note.com/solder_state/n/n4c600f2431c3 | PWM filtré et buffering |
| Mixer #27 | https://note.com/solder_state/n/nffc1a33053be | Gains et headroom |
| Euclidean #30 | https://note.com/solder_state/n/n433b32ea6dbc | Six sorties |
| Quantizer #7 | https://note.com/solder_state/n/nde97a0516f03 | Précision CV |
| S&H #47 | https://note.com/solder_state/n/n29b52f4f01f1 | Droop, acquisition |
| Analyseur #25 | https://note.com/solder_state/n/n6b4cc8d1c6b9 | Interface audio |
| Sample Drum #56 | https://note.com/solder_state/n/n950ed088c3cb | PWM, bruit |

## Moritz Klein / Erica EDU — les 9 manuels
https://www.ericasynths.lv/mki-x-esedu-diy-system/ (section Manual)
Sequencer, VCO, Wavefolder, S&H/noise, Mixer, VCF, EG, Dual VCA, Output Mixer. Le site annonce des manuels en téléchargement public; les téléchargements directs ont échoué dans l'environnement de travail. Ne pas republier ces manuels sans autorisation explicite. L'ancien PDF VCO est indexé à https://www.ericasynths.lv/media/VCO_MANUAL_v2.pdf . Les archives legacy importées ne sont pas les kits EDU.

## Autres ressources
- Kristian Blåsol, Modular in a Week : https://www.youtube.com/channel/UC9NeBnf-9pzDC3C86MeOJvA — liens vers schémas dans les descriptions.
- Look Mum No Computer : https://www.lookmumnocomputer.com/projects — 1222 VCO, 1114 filtre, 1161 multiple bufferisé, 1181 dual VCA; vérifier format (Kosmo ou Eurorack), niveaux, droits.
- Doepfer : https://www.doepfer.de/a100_man/a100t_e.htm — standard électrique, pas de copie locale.

## Ordre d'étude
1. Alimentation/protections, MIDI/CV, VCO, EG, VCA, sortie.
2. VCF, mixer, LFO, multiple de précision.
3. Séquenceur, quantizer, drum, effets.
Comparer chaque schéma au contrat ARCHITECTURE_V1, aux datasheets et aux mesures. Pas d'affirmation de conformité avant tests. Ne pas utiliser les Gerber d'origine pour fabriquer une version modifiée.
