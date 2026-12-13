# NicoSynth — R03 : stock modulaire, commandes de cinq panneaux

> **Point de départ actuel : [DEMARRAGE.md](../../../DEMARRAGE.md).** Sorties à placer dans `travail/` à la racine. [Conversion DipTrace/EAGLE](../CONVERSION_DIPTRACE.md). Les sections historiques ci-dessous ne décrivent pas la commande actuelle.

**Nouvelle stratégie : cinq exemplaires du panneau choisi par commande.** Le panneau par défaut P00 contient une seule occurrence de chaque modèle électronique distinct, soit 13 PCB pour 12 modules. L'ADSR comprend obligatoirement ses deux PCB avant/arrière. Les façades mécaniques sont exclues.

| Module | P00 stock | P01 essentiels | P02 spécialisés | Stock P00 (5 panneaux) |
|---|---:|---:|---:|---:|
| VCO AS3340 | 1 | 1 | 0 | 5 |
| VCF Vactrol | 1 | 1 | 0 | 5 |
| ADSR AS3310 (2 PCB) | 1 | 1 | 0 | 5 |
| VCA AS3360 | 1 | 1 | 0 | 5 |
| Mixer | 1 | 1 | 0 | 5 |
| LFO | 1 | 1 | 0 | 5 |
| Multiple actif | 1 | 1 | 0 | 5 |
| Atténuateur | 1 | 1 | 0 | 5 |
| Baby8 | 1 | 0 | 1 | 5 |
| Oscilloscope | 1 | 0 | 1 | 5 |
| Ringfolder | 1 | 0 | 1 | 5 |
| Line Out | 1 | 0 | 1 | 5 |
| Modules par panneau | 12 | 8 | 4 | 60 |
| PCB par panneau | 13 | 9 | 4 | 65 |

P00 est la première commande proposée; P01/P02 sont des alternatives de réassort (ne pas commander les trois par défaut). Le nombre de designs distincts doit être déclaré au fabricant : cinq exemplaires d'un panneau multidesign ne garantissent pas le tarif d'un PCB monodesign. MIDI-to-CV, alimentation, bus et rails restent externes. NS03 est une sortie passive vers une entrée ligne, pas un amplificateur casque.

## Commandes actuelles (KiCad 10 / KiKit 1.8.1)

Dans KiCad Command Prompt, depuis ce dossier. D'abord vérifier la sélection et les quantités, sans lancer KiCad :

```bat
python -m unittest test_panel_selection
python generer_panel.py --plan-only
python generer_panel.py --preset essentiels --plan-only
python generer_panel.py --preset specialises --plan-only
```

Première commande (P00), générateur candidat :

```bat
python generer_panel.py --out build_p00_stock
```

Sortie : `build_p00_stock/NicoSynth_R03_P00_STOCK_2L_MOUSEBITES_NON_QUALIFIE.kicad_pcb`. Les fichiers commande.json et stock_modules.csv distinguent quantités par panneau et pour cinq panneaux, et rapport.json inclut la sélection et l'ordre des références. Ce sont des inventaires de cartes/modules, pas une nomenclature de composants.

Réassort, uniquement selon besoin :

```bat
python generer_panel.py --preset essentiels --out build_p01
python generer_panel.py --preset specialises --out build_p02
python generer_panel.py --config configurations/CUSTOM_EXEMPLE.json --out build_reassort
```

Le JSON personnalisé contient name et modules (quantités entières positives par panneau); omettre les modules non souhaités. ADSR ajoute les deux cartes automatiquement. Quantité de commande fixée à 5. `--width` est une largeur maximale (300 mm par défaut). Recherche de placements par rangées pour réduire la surface, sans rotation des cartes; dimensions finales à vérifier dans rapport.json. Les ponts et les règles DRC restent inchangés.

Façades optionnelles : `python generer_panel.py --facades --out build_facades` (8 modèles distincts, 40 façades pour 5 panneaux). Les PCB avant électriques ADSR sont uniquement dans l'électronique.

## Schémas et audit associés au panneau

```bat
python generer_schemas.py --out build_schemas_p00 --panel "build_p00_stock\NicoSynth_R03_P00_STOCK_2L_MOUSEBITES_NON_QUALIFIE.kicad_pcb"
python audit_sources.py --build build_p00_stock --out audit_sources_p00
```

P00 : 13 feuilles électroniques plus index. Pour un autre panneau, transmettre exactement le même --preset ou --config au générateur de schémas. La sélection, l'ordre et les chemins source sont comparés au rapport du panneau avant préparation de la conversion EAGLE. Pas de F8 sur le panneau; la parité électrique et la conversion EAGLE restent à valider. L'audit indépendant des 13 modèles accepte un build P00 ou historique disposant de NS03 et du projet panneau.

Pour reproduire les diagnostics de l'ancien panneau de 17 PCB : `python generer_panel.py --preset historique --out build_historique`. Les anciens rapports et les commandes ci-dessous sont conservés à titre d'historique; pour reproduire une ancienne génération PCB ou schéma de 17 cartes, ajouter explicitement --preset historique et utiliser un dossier neuf.

## Etat de qualification

Le panneau 17 PCB V3 a été généré sous KiCad 10 mais reste non qualifié (DRC, notamment VCO au bord et freins thermiques). Les nouvelles sélections n'ont pas encore été exécutées dans KiCad; aucune correction DRC n'est masquée et aucune fabrication n'est autorisée par ce changement.

---

# Historique R03 (les quantités et commandes ci-dessous décrivent les anciennes versions)

## Détourage
Moat routé 2,5 mm; entraxe nominal des trous NPTH 0,8 mm, diamètre 0,5 mm; ponts 3 mm, 4 par carte si géométrie compatible; décalage initial 0,15 mm vers la chute (porté à 0,90 mm en V3); cadre de 7 mm et quatre trous d'outillage. Paramètres proposés, pas homologués PCBWay/AllPCB. Vérifier la proximité du cuivre, la solidité, les trous de façade et la largeur réelle des fraisages. Les contours internes sont conservés. Si un contour ou des ponts posent problème, le script s'arrête au lieu d'émettre un panneau incomplet.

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

Le journal du 9 décembre confirme la migration réussie des six sources historiques par cli_board_only, le chargement des 25 anciennes cartes et l'arrêt lors de l'import du Diode Ladder : 65 empreintes attendues, 14 importées, zéro piste dans le PCB source. Ce VCF est un travail en cours, non routé. Il reste intact dans R02 et est remplacé dans la sélection du panneau par CATs Vactrol VCF : carte principale (41 empreintes, 174 segments et 18 vias dans le fichier original), plus façade. C'est une alternative fonctionnelle, pas un filtre identique ; réponse et contrôle CV, approvisionnement des vactrols, assemblage mécanique et DRC à vérifier. Ce remplacement portait l'inventaire total à 26 PCB, désormais séparés en 17 électroniques et 9 façades optionnelles. Aucune carte des autres modules n'est retirée. Les sondes vérifient désormais la sélection réelle de KiKit (empreintes, pistes/vias, zones) avant l'assemblage et signalent les références exclues. Une carte électronique sans piste est refusée. Les règles de projet anciennes non reprises restent à contrôler. Les migrations sont tentées sans le projet historique en premier, méthode réussie sur le poste. Relancer selon les commandes actuelles ci-dessus. Le nouveau choix et le panneau ne sont pas encore validés nativement.

## Schémas globaux et préparation EAGLE 7.7 (candidats)

Les 17 PCB électroniques ont chacun un schéma source, soit 13 sources distinctes et 4 exemplaires supplémentaires (VCO, ADSR avant/arrière, atténuateur). Les façades mécaniques ne sont pas incluses. Depuis KiCad Command Prompt 10 :

```bat
python generer_schemas.py --out build_schemas --panel "build_electronique\NicoSynth_R03_ELECTRONIQUE_2L_MOUSEBITES_NON_QUALIFIE.kicad_pcb"
```

Le paramètre --panel est facultatif. Le générateur copie les sources dans des dossiers isolés, conserve leurs bibliothèques accessibles via les tables de symboles, utilise la migration native `kicad-cli sch upgrade --force`, exporte les netlists avant/après lorsque possible, puis construit une page d'index et 17 feuilles KiCad. Les références sont suffixées dans l'ordre de sélection du panneau; les labels globaux et symboles d'alimentation sont isolés par carte. Les partitions de broches connectées et les références sont comparées aux netlists des 17 sources indépendantes. La parité hiérarchique doit être exacte pour exporter le PDF global et préparer le dossier de conversion. Un échec de la netlist originale est signalé, pas assimilé à une migration vérifiée. Les anciennes bibliothèques cache peuvent manquer: ne pas remplacer un symbole inconnu au hasard. Voir rapport_schemas.json et les journaux sources/. Aucun fichier source n'est modifié. Le script n'a pas été testé sur KiCad 10 dans cet environnement.

**Ne jamais lancer F8 / Update PCB from schematic sur le panneau existant** : les identifiants de chemins hiérarchiques ne sont pas appariés au PCB, les empreintes mécaniques et les règles peuvent différer et le panneau contient des nets indépendants. La parité entre schéma global et PCB physique n'est pas garantie par la seule parité des schémas. Le panneau reste un fichier de fabrication distinct.

### Conversion EAGLE XML

KiCad ne fournit pas d'export EAGLE .sch/.brd. DipTrace documente l'import KiCad et l'export EAGLE XML dans son aide : https://www.diptrace.com/support/tutorials/help_html/. Utiliser une version récente compatible avec les fichiers KiCad 10 (à vérifier) et une licence adaptée au nombre de broches. Faire d'abord un essai sur un petit module.

1. DipTrace Schematic : File > Import > KiCAD Schematic, ouvrir le fichier racine NicoSynth_R03_SCHEMA.kicad_sch (avec les feuilles adjacentes). File > Export > Eagle XML/Eagle Schematic, enregistrer NicoSynth_R03.sch.
2. DipTrace PCB Layout : File > Import > KiCAD board, ouvrir panel_source.kicad_pcb. File > Export > Eagle board, enregistrer NicoSynth_R03.brd. Ne pas recréer le routage à partir du schéma.
3. Vérifier la version XML et ouvrir les deux fichiers sur EAGLE 7.7. Si la passerelle émet du XML plus récent, ne pas modifier simplement le numéro de version; utiliser une véritable exportation 7.x compatible. Les limites de licence EAGLE sur les dimensions et les feuilles peuvent interdire un panneau global; conserver aussi les modules individuels.

Exemple de contrôle après export (adapter les chemins) :

```bat
python audit_eagle.py --kicad-board "build_schemas\conversion_eagle_NON_QUALIFIE\panel_source.kicad_pcb" --eagle-board "NicoSynth_R03.brd" --kicad-netlist "build_schemas\schema_global.xml" --eagle-schematic "NicoSynth_R03.sch" --out audit_eagle.json
```

Ce contrôle compare les références, pads et groupes de connexions (hors groupes de broches uniques), et donne les inventaires géométriques. Il ne valide pas les dimensions exactes, les formes de pads, les zones, l'isolement électrique, les contours, les mousebites, le perçage ou la compatibilité effective EAGLE 7.7. Contrôler séparément ERC/DRC, consistance schéma/PCB et comparer les Gerber + fichiers de perçage aux originaux. Ni les fichiers EAGLE ni le panneau converti ne sont produits ici; la passerelle graphique est nécessaire. Aucun export de fabrication validé.

## Correctif sauvegarde KiKit 1.8.1 et diagnostics schématiques

Le panneau électronique de 17 cartes a passé l'import, les ponts et trous d'outillage sur le poste utilisateur, mais KiKit échouait dans transferProjectSettings : "Merging of DRC rules of multiple boards is currently unsupported". La sauvegarde en deux phases n'était donc pas terminée. Ne pas utiliser le PCB intermédiaire de l'ancien build.

Le générateur utilise désormais inheritDrc=False dans appendBoard pour ne pas demander à KiKit de fusionner les projets DRC complets. Le projet panneau est autonome; les règles source (.pro/.kicad_pro/.kicad_dru) présentes sont archivées sous regles_sources/ par carte. Les contrôles d'intégrité et le DRC final restent actifs. Un PASS de ce DRC n'est PAS une validation des règles d'origine; contrôler séparément chaque PCB et les contraintes de fabrication avant toute commande. En cas d'exception Python pendant save, le PCB partiel est renommé INCOMPLET_. Utiliser le nouveau dossier :

```bat
python generer_panel.py --out build_electronique_v2
```

Le rapport.json n'est écrit qu'après sauvegarde complète et tentative de DRC; sortie 2 signifie DRC non réussi ou absent (vérifier le rapport), pas un panneau certifié.

Pour les schémas, le journal fourni ne donne que l'exception récapitulative. Le rapport existant build_schemas/rapport_schemas.json contient le détail. Le générateur corrigé affiche directement les erreurs par carte, les commandes CLI et codes de sortie, conserve les exceptions et réessaie la migration dans un dossier isolé avec ou sans ancien projet. Il vérifie aussi la présence des références des composants des schémas historiques et refuse les inventaires vides. Les tables de symboles sont conservées dans chaque tentative. Aucun symbole manquant n'est substitué au hasard. Les échecs de résolution des anciennes bibliothèques nécessiteront les journaux exacts et éventuellement les bibliothèques cache d'origine.

```bat
python generer_schemas.py --out build_schemas_v2 --panel "build_electronique_v2\NicoSynth_R03_ELECTRONIQUE_2L_MOUSEBITES_NON_QUALIFIE.kicad_pcb"
```

Si le schéma global échoue, transmettre rapport_schemas.json (ancien ou nouveau) et les logs indiqués. Pas de F8 sur le panneau. La conversion EAGLE reste à faire après validation. Correctifs non exécutés nativement dans notre environnement.

## DRC v2 : corrections de panélisation et comparaison des cartes sources

Le rapport utilisateur du 9 décembre 2026 contient 1209 violations (490 erreurs, 719 avertissements), 0 élément non connecté. Répartition : 112 cuivre/contour, 92 isolation électrique, 79 isolation perçages, 70 PTH dans courtyards, 61 NPTH dans courtyards, 42 chevauchements courtyards, 34 freins thermiques; avertissements : 297 bibliothèques, 414 sérigraphie/textes, 6 extrémités de piste et 2 pointes de cuivre. Parmi les 79 violations d'isolation des perçages, 78 impliquent KiKit_MB; parmi les 61 NPTH dans courtyards, 59 impliquent KiKit_MB. Parmi les 92 erreurs d'isolation électrique, 88 sont à moins de 1,5 micromètre de la règle de zone 0,508 mm. Les autres concernent RESET du Baby8 (trois distances nulles à GND et une distance 0,233 mm au +9V).

Corrections :
- Offset des mousebites de 0,15 à 0,90 mm vers les chutes; diamètre 0,5 mm et pitch cible 0,8 mm inchangés. Le bord du trou est nominalement à 0,65 mm du contour de la carte. Un petit ergot subsistera à ébavurer; contrôler résistance du pont, jeu mécanique et tolérances du fabricant.
- Recalcul de toutes les zones par KiKit (refillAllZones=True). Les plans cuivre doivent être contrôlés de nouveau après génération, y compris au niveau des ponts.
- DRC de chaque source effective distincte dans DRC_SOURCES/ et comptage des violations finales dans rapport.json. Les sources migrées peuvent ne pas avoir les règles projet historiques : ce sont des références de comparaison, pas des DRC certifiés avec les règles originales.
- Corrige le champ mode du rapport. Aucune règle d'isolation abaissée; aucune violation ignorée.

**Reste bloquant :** le VCO AS3340 présente une piste NEG HARD SYNC IN de 0,25 mm au bord droit, centre à x=243,075 mm dans la source, avec une piste d'un autre net parallèle à x=242,625 mm. Un déplacement direct vers l'intérieur n'est pas sûr. Revoir le routage local et la mécanique avec les DRC sources, sans modifier aveuglément le contour de 40 mm. Vérifier également la masse du Baby8 autour de RESET après recalcul, les freins thermiques et tous les autres défauts de contour. Les courtyards des modules superposés (Arduino, commandes, etc.) exigent une vérification d'assemblage; les warnings de librairies ne justifient pas de remplacer les empreintes existantes automatiquement.

Relancer : `python generer_panel.py --out build_electronique_v3`. Comparer DRC_PANEL.txt, rapport.json et DRC_SOURCES/. Les modifications ne sont pas exécutées nativement ici. Ne pas commander sur la seule base de ce correctif; vérifier les règles d'origine, la parité schéma/PCB et les Gerbers après résolution des défauts.

## Audit source V3 et nettoyage ciblé

Le ZIP de diagnostic des 13 sources distinctes donne 181 erreurs et 673 avertissements avant recalcul des zones, zéro pad non connecté. VCA (38 avertissements) et LINE (aucun signalement) sont sans erreur avec leurs propres paramètres. Les contraintes source de cuivre/contour sont 0 mm (VCO) ou 0,025 mm (ADSR/VCA/LFO) contre 0,5 mm pour le panneau; les anciens projets ne sont pas un référentiel de fabrication.

Le DRC individuel révèle aussi un croisement D10/-5VA sur le LFO, à 10,16 / 77,47 mm (segment nul). Le nettoyage supprime 113 segments de longueur nulle entièrement inclus dans le perçage d'un via traversant du même net : LFO 18, VCF 7, Mixer 11, Multiple 13, Baby8 37, Ringfolder 27. Les pistes de longueur non nulle, vias, zones, empreintes et contours restent inchangés. Trois segments LFO et un Ringfolder non couverts par un via correspondant sont conservés. Les 20 segments de Display relèvent de la PR14 séparée.

Pour contrôler les cartes individuellement sans régénérer le panneau, depuis le KiCad Command Prompt 10 :
```bat
python audit_sources.py --build build_electronique_v3 --out audit_sources_v4
```
Le script prend les sources actuelles du dépôt et le NS03 du build précédent, travaille uniquement sur des copies, convertit les anciens PCB sans leur .pro (méthode validée sur ce poste), puis lance deux DRC avec recalcul des zones : paramètres du projet source disponible et paramètres communs du projet autonome du panneau. Les règles historiques non migrées restent un point de contrôle. Les exclusions explicites du projet commun sont retirées. Les rapports et leur synthèse sont regroupés dans audit_sources_v4/Diagnostic_sources.zip. Le code retour 0 du script signifie audit exécuté, pas conformité électrique. Aucune contrainte de contour n'est abaissée. La compatibilité de l'audit natif reste à tester.

Reste à traiter : les pistes au bord du VCO (six violations à distance nulle sur deux exemplaires), les autres marges insuffisantes selon le fabricant choisi, les 41 thermiques du panneau V3 (notamment masse), et les collisions mécaniques réelles. Ne pas supprimer les erreurs par des exclusions générales, ne pas élargir les cartes sans vérifier leur encombrement Eurorack.
