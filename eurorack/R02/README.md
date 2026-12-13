# NicoSynth Eurorack — catalogue actif R02 / fabrication candidate R03

**C'est le dossier de référence actuel.** R02 désigne le catalogue de sources ; R03 désigne la génération des panneaux et l'alimentation. Ne pas chercher de dossier R03 concurrent à la racine. [Démarrage](../../DEMARRAGE.md) · [Conversion DipTrace/EAGLE](CONVERSION_DIPTRACE.md).

| Dossier | Usage |
|---|---|
| [modules/](modules/) | Catalogue de PCB et schémas, incluant des alternatives non sélectionnées |
| [panel_R03/](panel_R03/) | Génération P00/P01/P02, schémas regroupés, audit |
| [power_R03/](power_R03/) | PSU hybride V2, bus 12 prises, P03 bloqué |
| [provenance_R01/](provenance_R01/) | Manifestes des imports historiques ; les fichiers lourds sont en archive |

## Sélection de première commande

La sélection effective est définie par `panel_R03/generer_panel.py --plan-only`. P00 = 13 PCB distincts (12 modules), cinq exemplaires de chaque. Ce tableau identifie les modèles, pas un statut de validation.

| Module | Source |
|---|---|
| VCO | [AS3340](modules/OSC_AS3340/) |
| VCF | [Vactrol VCF](modules/importes/hagiwo_cats/Modules/Standard%20Line/Vactrol%20VCF/) — pas le Diode Ladder non routé |
| ADSR | [AS3310](modules/analog_rafaelmartins/modules/as3310-adsr/pcb/) — avant électrique + arrière indissociables |
| VCA | [AS3360](modules/analog_rafaelmartins/modules/as3360-vca/pcb/) |
| Mixer | [4Ch Mixer](modules/importes/hagiwo_cats/Modules/Standard%20Line/4Ch%20Mixer/) |
| LFO | [Sync LFO](modules/importes/hagiwo_cats/Modules/HAGIWO/Sync%20LFO/) |
| Multiple | [Buffered Multiple](modules/importes/hagiwo_cats/Modules/Slim%20Line/Buffered%20Multiple/) |
| Atténuateur | [Single Attenuator](modules/importes/hagiwo_cats/Modules/Slim%20Line/Single%20Attenuator/) |
| Séquenceur | [Baby8](modules/importes/hagiwo_cats/Modules/Standard%20Line/Baby8%20Sequencer/) |
| Oscilloscope | [Display](modules/importes/hagiwo_cats/Modules/HAGIWO/Display/) |
| Ringfolder | [Ringfolder](modules/importes/hagiwo_cats/Modules/HAGIWO/Ringfolder/) |
| Line Out | [NS03_LINE](modules/NS03_LINE/) — schéma, BOM et nets ; PCB généré |

Les dossiers Front de CATs sont des façades mécaniques exclues par défaut. Ne pas les confondre avec la carte avant électrique AS3310. MIDI-to-CV externe. Alimentation et bus sur P03 séparé, non qualifié.

## Qualification

Le panneau historique de 17 cartes a été généré sous KiCad 10 et exporté via DipTrace en EAGLE XML 7.5. Le P00 et les schémas groupés restent à valider. Le DRC des sources (notamment les pistes VCO au contour et les freins thermiques) et la parité des empreintes AS3340 doivent être traités. Le PSU hybride n'est pas routé ; ne pas contourner le verrou P03. Aucune version n'est libérée pour fabrication.

[PCB_ORIGINAUX.md](PCB_ORIGINAUX.md) et [inventaire_pcb.json](inventaire_pcb.json) décrivent l'import initial (empreintes Git d'origine, pas les SHA des corrections ultérieures). [inventaire.json](inventaire.json) et le script `convertir_et_verifier.py` restent des outils d'inventaire/migration du catalogue, pas la procédure de génération du P00. Les chemins PDF R01 sont à chercher dans l'archive.

## Attribution et historique

Les circuits analogiques de Rafael Martins sont inchangés, issus de https://github.com/rafaelmartins/eurorack (arbre 0da3d7d3128ad855f97179a8e1185ff3641fa1fd), matériel CERN-OHL-S-2.0. Les sources correspondantes complètes restent accessibles à cette URL et dans l'arbre indiqué ; les PCB des modules sélectionnés sont également recopiés ici. Le VCO est issu de https://github.com/mohoyt/as3340_vco (arbre 6a99a37a1d5c187e6c8ac0f35fed1b12cf958e5d). Les fichiers LICENSE et README amont sont conservés. Les sources CATs conservent leurs licences propres (matériel CC BY-NC-SA 4.0 sauf indication contraire) et la provenance dans R01. Pas de changement de licence implicite.

Les sources et notices tierces demeurent dans les dossiers correspondants ; provenance R01 conservée localement et sources complètes dans [l'instantané d'archive](https://github.com/nvmods/nicosynth/tree/6edb46836024080b99023d4c755ea964812ea24d/eurorack/R01). [README R02 avant nettoyage](https://github.com/nvmods/nicosynth/tree/6edb46836024080b99023d4c755ea964812ea24d/eurorack/R02/README.md). NS03_LINE a été déplacé depuis R01 sans modification de ses fichiers. Aucun changement de licence implicite.
