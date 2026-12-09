# NicoSynth — panneau complet R03 (candidat non qualifié)

Un seul panneau FR4 2 couches 1,6 mm, avec 26 cartes détachables, pas de V-cut. Les sources R02 restent intactes. Les faces électriques/mécaniques importées sont incluses; les faces personnalisées restent à concevoir si désiré. Le panneau ne comporte aucune interconnexion électrique entre modules.

| Module | Quantité | PCB |
|---|---:|---:|
| AS3340 VCO | 2 | 2 |
| CATs Vactrol VCF | 1 | 2 |
| AS3310 ADSR | 2 | 4 |
| AS3360 VCA | 1 | 1 |
| CATs 4Ch Mixer | 1 | 2 |
| HAGIWO Sync LFO | 1 | 2 |
| CATs Buffered Multiple | 1 | 2 |
| CATs Single Attenuator | 2 | 4 |
| CATs Baby8 Sequencer | 1 | 2 |
| HAGIWO Display / scope | 1 | 2 |
| HAGIWO Ringfolder | 1 | 2 |
| NS03 LINE stéréo passive | 1 | 1 |
| **Total** | **15** | **26** |

MIDI-to-CV du commerce, alimentation basse tension ±12 V (et +5 V si les modules l'exigent), bus d'alimentation et rails mécaniques hors panneau. Le Power Module CATs est une interface secteur pour PSU externe, pas un convertisseur ±12 V : volontairement exclu. Ne pas utiliser NS03 pour piloter directement un casque; il s'agit d'une atténuation passive 10k/1k vers une entrée ligne haute impédance avec jacks câblés sur headers.

## Génération Windows KiCad 9 ou 10
Ouvrir **KiCad Command Prompt** (pas le Python ordinaire de Windows), puis:
```bat
python -m pip install --upgrade kikit
cd /d "C:\chemin\vers\nicosynth\eurorack\R02\panel_R03"
python generer_panel.py
```
Si nécessaire, définir KICAD9_FOOTPRINT_DIR vers le dossier des empreintes officielles KiCad 9. Consulter https://yaqwsx.github.io/KiKit/latest/installation/windows/ pour l'installation. Pour réessayer après génération, choisir un nouveau dossier: python generer_panel.py --out build2. Ajuster --width 300 (mm) si nécessaire. Le script calcule la hauteur et le plan réel depuis les contours natifs, pas depuis une taille Eurorack supposée. Les routes du NS03 candidat sont générées depuis le BOM et le NETS.csv de R01. Les 25 autres PCB sont importés sans refaire leur routage; les références et nets sont rendus uniques par KiKit. Un contrôle de nombre d'empreintes/pistes/zones interrompt le processus si une carte est incomplète.

Sorties: NS03_LINE_CANDIDAT.kicad_pcb, NicoSynth_R03_COMPLET_2L_MOUSEBITES_NON_QUALIFIE.kicad_pcb, rapport.json, DRC_PANEL.txt si kicad-cli présent. Le script retourne 2 en cas de DRC non réussi ou absent. Aucun Gerber ni ZIP de commande n'est exporté automatiquement.

## Détourage
Moat routé 2,5 mm; entraxe nominal des trous NPTH 0,8 mm, diamètre 0,5 mm; ponts 3 mm, 4 par carte si géométrie compatible; décalage 0,15 mm vers la chute; cadre de 7 mm et quatre trous d'outillage. Paramètres proposés, pas homologués PCBWay/AllPCB. Vérifier la proximité du cuivre, la solidité, les trous de façade et la largeur réelle des fraisages. Les contours internes sont conservés. Si un contour ou des ponts posent problème, le script s'arrête au lieu d'émettre un panneau incomplet.

## Blocages avant fabrication
- Ce script n'a pas été exécuté avec KiCad/KiKit dans l'environnement ChatGPT. Le fichier panneau n'est pas encore généré ni testé.
- AS3340: corriger et vérifier la parité J1/SW1/SW2 entre PCB amont et schéma R02.
- Contrôler ERC/DRC de chaque module, les PCB historiques, les empreintes, les faces appariées, les rails, le sens des connecteurs, et les niveaux CV/audio.
- NS03: vérifier la parité schéma/PCB et tester l'atténuation avec une charge ligne réelle.
- Scope HAGIWO: documentation amont indique 5 Vpp; respecter la plage d'entrée, utiliser atténuation si nécessaire. Programmer les firmwares, calibrer les oscillateurs.
- Vérifier le nombre de designs déclaré au fabricant et les conditions du détourage multi-design. Conserver les licences et notices de R02. Ne commander qu'après validation électrique, mécanique, DRC, inspection Gerber et accord fabricant.

## Diagnostic des arrêts natifs Windows

KiKit 1.8 minimum (prise en charge de KiCad 9/10). Fermer les éditeurs PCB avant le lancement. Vérifier `python -c "import pcbnew; print(pcbnew.Version()); print(pcbnew.__file__)"`. Exécuter `python generer_panel.py --out build_diag`. Chaque carte source distincte est sondée dans un processus indépendant; les copies identiques réutilisent les dimensions et l'inventaire. La création de NS03 est aussi isolée. Le superviseur conserve la sortie complète et le code retour natif dans generation.log, y compris si l'assemblage s'arrête brutalement. Les journaux individuels sont dans probes/. Le script s'arrête si une sonde échoue; il ne retire aucun PCB pour contourner l'erreur. Le fichier panneau reste non qualifié tant que tous les contrôles ne sont pas effectués. Les messages wxWidgets "Adding duplicate image handler" ne suffisent pas à déterminer la cause de l'arrêt. En cas d'échec transmettre generation.log (et le journal de la sonde en échec si applicable).

## Migration des six sources historiques (KiCad 5)

Le journal du poste KiCad 10.0.8 / KiKit 1.8.1 identifie six sources distinctes qui provoquent une access violation dans LoadBoard : Mixer, Buffered Multiple, Single Attenuator (deux exemplaires), Baby8, Display et Ringfolder. Toutes portent la version 20171130 et ont un ancien projet .pro. La cause interne précise n'est pas confirmée.

Relancer dans un nouveau dossier : `python generer_panel.py --out build_migration`. En cas de crash sur une source historique, le script essaie la conversion native KiCad 10 `kicad-cli pcb upgrade --force` sur une copie sans ancien projet en priorité puis, en cas d'échec, sur une copie avec projet. Il essaie ensuite le chargement isolé sans ancien projet. Si KiCad 9 est installé à son emplacement standard, son Python est utilisé comme dernier pont de migration; sinon on peut préciser `--legacy-python "C:\Program Files\KiCad\9.0\bin\python.exe"`. Aucun fichier source n'est modifié. Chaque copie récupérée doit repasser la sonde KiCad 10 et conserver le nombre d'empreintes, de pistes/vias et de zones. Les règles de projet et la parité des nets/cuivre restent à vérifier, spécialement pour les copies sans projet. Aucun PCB n'est omis. Les journaux sont dans probes/, les copies dans migration/, le bilan dans migration.json. Si toutes les méthodes échouent, ouvrir une copie dans KiCad 9, enregistrer, puis contrôler la parité avant réintégration. La migration n'a pas été exécutée dans notre environnement.

## Remplacement du VCF Diode Ladder (R03)

Le journal du 9 décembre confirme la migration réussie des six sources historiques par cli_board_only, le chargement des 25 anciennes cartes et l'arrêt lors de l'import du Diode Ladder : 65 empreintes attendues, 14 importées, zéro piste dans le PCB source. Ce VCF est un travail en cours, non routé. Il reste intact dans R02 et est remplacé dans la sélection du panneau par CATs Vactrol VCF : carte principale (41 empreintes, 174 segments et 18 vias dans le fichier original), plus façade. C'est une alternative fonctionnelle, pas un filtre identique ; réponse et contrôle CV, approvisionnement des vactrols, assemblage mécanique et DRC à vérifier. Le panneau cible passe donc à 26 PCB pour 15 modules DIY. Aucune carte des autres modules n'est retirée. Les sondes vérifient désormais la sélection réelle de KiKit (empreintes, pistes/vias, zones) avant l'assemblage et signalent les références exclues. Une carte électronique sans piste est refusée. Les règles de projet anciennes non reprises restent à contrôler. Les migrations sont tentées sans le projet historique en premier, méthode réussie sur le poste. Relancer avec `python generer_panel.py --out build_vcf`. Le nouveau choix et le panneau ne sont pas encore validés nativement.
