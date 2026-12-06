# PATCHCORE RC4 — banc de validation, 2 panneaux détachables

**CANDIDAT NON LIBÉRÉ POUR FABRICATION.** Ce pack panélise les 15 PCB du banc RC4 ; il ne corrige pas les défauts électriques ou mécaniques potentiels des sources RC4. Aucun Gerber n'est livré. Les deux fichiers PCB sont autonomes, sans schéma global : les schémas unitaires restent la référence pour l'ERC et la parité.

## Contenu
- PANEL_2L/PATCHCORE_BANC_2L.kicad_pcb : 231 x 327 mm, 7 cartes / 6 designs.
- PANEL_4L/PATCHCORE_BANC_4L.kicad_pcb : 412 x 280 mm, 8 cartes / 7 designs.
- Chaque dossier contient le projet KiCad, le plan de placement, les attaches, la correspondance des références, l'aperçu à l'échelle et les contrôles géométriques.
- generate_panels.py et verify_panels.py : génération reproductible et vérification indépendante à partir du pack PATCHCORE_RC4_PACK_BANC_MINIMAL.zip décompressé. Python + shapely + matplotlib requis ; le parseur est fourni dans generateurs/validate_kicad.py du pack source.

## Construction mécanique
FR4 1,6 mm (comme sources), espaces de fraisage 2,5 mm ; 8 mm entre cartes afin de conserver une âme de 3 mm entre deux rainures. Rail extérieur minimum 8 mm. Les attaches sont larges de 6 mm, avec 6 trous non métallisés de diamètre 0,6 mm, au pas de 1 mm (0,4 mm de matière entre trous). Les centres sont décalés de 0,15 mm vers la chute ; léger ébavurage après séparation. 4 trous d'outillage NPTH de 3,2 mm et 3 fiducials par panneau. Le diamètre réel de l'outil de fraisage et ses rayons d'angle relèvent du DFM fabricant ; ne pas imposer une fraise de 2,5 mm. Les contours de chaque ouverture sont fermés sur Edge.Cuts, il n'y a pas de V-score. Conserver les panneaux non séparés à la livraison.

## Contrôles
La comparaison indépendante établit que les pistes, vias, zones (non remplies), pastilles et géométries locales des empreintes sources sont conservés par translation. Chaque sous-carte a son propre préfixe de réseau. Les références dupliquées sont renommées dans le panneau ; le marquage d'origine est préservé sur la sérigraphie via texte utilisateur. La séparation mécanique est vérifiée géométriquement. Les contrôles ne valident pas la qualité du routage initial, les empreintes, la compatibilité des composants, les retours de courant, l'USB différentiel ni le circuit audio.

## Avant toute commande
1. Ouvrir les projets KiCad unitaires RC4, corriger les ERC/DRC et qualifier les empreintes, le cuivre de puissance, l'audio, l'USB et les alimentations. Les plans de masse doivent être remplis et contrôlés. Le filtre SSI2164 n'est pas encore intégré au DSP. Régénérer les panneaux après chaque correction source.
2. Ouvrir les deux panneaux dans KiCad 9, vérifier les contours, les trous NPTH, les références et le stackup ; appuyer sur B pour remplir les zones, enregistrer. DRC natif sans comparaison de schéma pour les panneaux seuls, examiner erreurs, avertissements, trous et dégagements ; aucune erreur ne doit rester non résolue. Les problèmes hérités du RC4 restent à traiter.
3. Après validation électrique et mécanique, exporter Gerbers F.Cu/B.Cu (+ In1.Cu et In2.Cu sur 4L), F.Mask/B.Mask, F.SilkS/B.SilkS, Edge.Cuts et Excellon PTH/NPTH séparés, même origine. Vérifier dans GerbView : contours et toutes les ouvertures, perçages de rupture, isolation, plans de masse, bonnes couches. Le script PowerShell est une aide à l'export, il exige validation explicite et DRC réussi ; il ne remplace pas ces vérifications.
4. Demander un devis pour 1 et 5 panneaux de chaque type ; comparer aux devis des 13 designs séparés. Déclarer 6 designs distincts pour le panneau 2L et 7 pour le 4L. Un panneau de chaque fournit un banc complet. Ne pas déclarer un design unique : le fournisseur peut appliquer un surcoût multi-design.
5. Demander la confirmation DFM pour le fraisage, les attaches, la largeur des rails, les dimensions et le stackup. Préférer la séparation des cartes nues avant assemblage pour éviter la contrainte mécanique sur les composants.

## Fabricants
PCBWay : https://www.pcbway.fr/helpcenter/panel_issues/Instructions_and_methods_for_panel_PCB___FPC_flexible_PCB.html
Capacités : https://www.pcbway.fr/pcb_prototype/PCB_Manufacturing_tolerances.html
Devis : https://www.pcbway.com/QuickOrderOnline.aspx
ALLPCB : https://www.allpcb.com/advanced_pcb_manufacturing_capability.html
Devis : https://www.allpcb.com/fr-FR/online_pcb_quote_new.html

Réglages de départ pour demande de devis : FR4 1,6 mm, cuivre externe 1 oz, cuivre interne standard à préciser, masque vert, sérigraphie blanche, HASL sans plomb (ENIG si besoin), test électrique, livraison en panneaux, pas de V-score. Cuivre/épaisseur à confirmer après validation de la puissance et des empreintes. Prix non vérifiés, devis fabricant indispensable.
