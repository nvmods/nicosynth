# NicoSynth Eurorack — R01, préparation du routage manuel

**Statut : prototype NON LIBÉRÉ.** Aucun PCB ni Gerber fourni, aucun routage automatique. Nouveau projet Eurorack indépendant de l'ancienne matrice de patch logique. Ne jamais connecter les prises de l'ancien système de patch à du CV/audio réel.

## 1. Ce qui est effectivement livré

Quatre projets KiCad indépendants, avec `.kicad_sch`, bibliothèque de symboles locale, `.kicad_pro` minimal, nomenclature et table des nets. Schémas originaux NicoSynth, non issus d'une transcription vérifiée des documents Erica/HAGIWO :

| Projet | Fonction | Alimentation |
|---|---|---|
| NS01_MULT | Multiple passif 1→3 | aucune |
| NS02_ATT | Double atténuateur passif | aucune |
| NS03_LINE | Adaptateur niveau ligne stéréo, sans blocage DC | aucune |
| NS04_MIX | Mixeur audio/CV trois voies, deux étages TL072, gain nominal +1 par voie | ±12 V |

Choix provisoire : THT, jacks TS 3,5 mm et potentiomètres linéaires déportés (connecteurs 2 ou 3 broches au pas de 2,54 mm). Les références J ne sont donc pas des empreintes de jacks/potentiomètres de façade. Remplacer les empreintes après sélection et mesure des composants réels si montage direct sur PCB. BOM : pour chaque Jack_TS_Header, prévoir en plus un jack TS et son câblage ; pour chaque Pot_Header, un pot 100k linéaire et son câblage. Les symboles sont embarqués et la table de bibliothèque locale permet de les modifier. Les deux potentiomètres du NS02 et les trois du NS04 sont des composants externes.

**Limites** : aucune exécution KiCad dans l'environnement de génération (CLI absent). Validations statiques seulement : références distinctes, correspondance broches/nets, nets non isolés, syntaxe parenthésée. Ouvrir dans KiCad 10, vérifier affichage et ERC ; contrôler toutes les empreintes, notamment le connecteur IDC, les broches de façade et le diamètre/pas des électrolytiques. Des avertissements ERC d'alimentation (rails via diodes sans PWR_FLAG) sont possibles ; les résoudre après vérification, pas par exclusion globale. Le mixeur est une proposition générique et non une copie du Polivoks Mixer ; il n'a pas été simulé ni testé.

## 2. Importer les sources tierces

L'archive des ressources récupérées dans la conversation précédente n'est pas disponible dans cet environnement et les téléchargements sortants sont bloqués. Les schémas tiers ne sont **pas** inclus dans ce ZIP. Le script local permet de récupérer leurs dépôts, conserver les originaux, extraire les archives et inventorier les fichiers réellement disponibles. Il ne convertit jamais un PDF en faux schéma.

Sur le P15 (Python 3.10+, Git for Windows, KiCad 10 installés), double-cliquer sur `IMPORTER_SOURCES.bat` ou exécuter :

```
python import_sources.py --upgrade --erc
```

Si le pack précédent est déjà téléchargé :

```
python import_sources.py --local-only --archive "C:\chemin\ancien_pack.zip" --upgrade --erc
```

Pour sélectionner une seule source : `python import_sources.py --repo europi --destination import_europi --upgrade --erc`.
Chaque exécution exige un dossier de destination neuf pour éviter d'écraser un travail en cours. Si nécessaire, spécifier `--kicad-cli "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"`. Le script clone les sources à leur HEAD courant et enregistre le commit exact dans `PROVENANCE.json`. Les fichiers PDF et licences restent dans les références, et les projets natifs dans `schemas_a_router` (sans cartes routées, Gerbers ou fichiers de routage). Les archives ZIP du premier niveau sont développées une fois ; en cas d'archives imbriquées plus profondément, les extraire séparément. `INVENTAIRE.csv` indique les schémas natifs, legacy, non-KiCad, PDF, erreurs et ERC si demandé. Les éventuels fichiers EAGLE XML doivent être importés manuellement avec KiCad ; un PDF/JPG nécessite une transcription pin par pin.

Les dépôts tiers restent sous leur licence d'origine. Ne pas supprimer les avis d'auteur ni republier un dérivé sans vérifier les conditions. Aucun push ni PR GitHub effectué. Ne pas envoyer de PR générée par IA à EuroPi : le projet la refuse.

## 3. Sources retenues et état

| Source | Destination/usage | État |
|---|---|---|
| [Erica Synths DIY](https://github.com/erica-synths/diy-eurorack) | VCO3, Polivoks VCF, Dual VCA, Envelope, Mixer, Modulator, MIDI-CV, Output (et autres) | ZIP originaux à récupérer ; PDF à retranscrire si aucun schéma natif. CC BY-SA 3.0. |
| [HAGIWO MOD1](https://github.com/modulove/MOD1) | Plateforme Arduino CV/Gate | Import à inventorier ; firmware et circuit à conserver ensemble |
| [HAGIWO VDCO / Metamorphart](https://github.com/Metamorphart/HAGIWO-Arduino-VDCO) | VCO Arduino, trois modes | Adaptation communautaire, KiCad annoncé ; source à récupérer |
| [CATs-Eurosynth](https://github.com/mzuelch/CATs-Eurosynth) | HAGIWO Arduino VCO, trigger, ringfolder, multiout, autres analogiques | Adaptations communautaires déjà réalisées en KiCad ; licence par sous-projet à vérifier |
| [Crows HagiwoVCO](https://github.com/crowselectromusic/HagiwoVCO) | Alternative CMS au VDCO | Projet annoncé non validé par son auteur ; ne pas fabriquer tel quel |
| [EuroPi](https://github.com/Allen-Synthesis/EuroPi) | CV/LFO/enveloppes/séquences numériques selon firmware | Sources natives selon révision ; matériel CERN OHL-S v2, logiciel Apache 2.0 |
| [Moritz Klein / mki x es.EDU](https://www.ericasynths.lv/mki-x-esedu-diy-system/) | VCO, VCF, VCA, EG, mixeur, séquenceur, S&H, wavefolder, sortie | Manuels à récupérer ; licence à vérifier avant redistribution |
| Kristian Blåsol / LMNC | Références de conception | Non intégrés ; sources et droits à vérifier |

Le PDF [Erica DIY Polivoks Mixer](https://www.ericasynths.lv/media/DIY_Polivoks_Mixer.pdf) a été identifié, mais son image n'a pas pu être inspectée. Ne pas traiter NS04 comme une transcription : le PDF original utilise notamment des condensateurs de couplage et des protections que NS04 ne reproduit pas.

## 4. Routage à la main

1. Ouvrir un `.kicad_pro` puis le `.kicad_sch` associé dans KiCad 10. Enregistrer sous le format courant. Exécuter `VERIFIER_MODULES.bat` pour ERC, export netlist et PDF local si disponible.
2. Vérifier les valeurs, le modèle réel des composants, les brochages, les nets et les empreintes. Créer un nouveau PCB vierge, puis F8 (mettre à jour depuis le schéma). Ne pas utiliser les empreintes de connecteurs comme jacks sans vérification.
3. Définir largeur HP et position des jacks/potentiomètres après choix mécanique ; utiliser le format 3U. Par défaut deux couches et plan de masse continu. Placer les condensateurs de découplage de NS04 au plus près des broches 8 et 4 de U1 ; vérifier diode et détrompage du ruban rouge (-12 V). Le connecteur 10 broches : 1–2 -12 V, 3–8 GND, 9–10 +12 V. Vérifier numérotation sur l'empreinte et le câble.
4. Router les pistes d'entrée et les contre-réactions courtes, éloignées des signaux numériques ; pas de fente de masse sous le trajet audio. Utiliser une alimentation de labo ±12 V limitée en courant au premier démarrage, contrôler les rails, offset et échauffement avant connexion CM1A. Ne jamais alimenter des modules hors spécification.
5. Tester chaque fonction au générateur/oscilloscope puis avec le CM1A. Vérifier DRC/ERC et la parité schéma/PCB ; aucune fabrication sans contrôle physique du montage.

## 5. Ordre des prochains modules

CM1A acheté en premier (si clavier USB-only, prévoir PC/hôte USB). Ensuite : VCO compatible 1 V/oct (HAGIWO natif en premier candidat, VCO analogique en parallèle), VCA, enveloppe et VCF, puis modulations. Sans VCO, VCA et enveloppe (ou gate converti en CV approprié), le CM1A seul ne génère pas d'audio. Les filtres/enveloppes commerciaux restent optionnels. Les multiples passifs ne sont pas adaptés au pitch de précision ; prévoir un multiple actif à faible offset par la suite.

Cibles électriques NicoSynth : ±12 V, jacks TS, audio nominal ±5 V, pitch 1 V/oct, gates 0/5 V nominales, CV uni/bipolaires selon module. Ne pas imposer ces valeurs à des sources tierces sans vérifier leur documentation. L'ancien patch logique ne doit pas servir de bus CV.
