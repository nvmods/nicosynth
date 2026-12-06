# Consolidation V4.5-RC2

## Filtre
Nouveau VCF mono indépendant SSI2164, circuit de référence figure 12 de la fiche technique révision 3.4 (https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf). Trois intégrateurs, cellule de résonance, clamps, compensation Cx 220 pF initiale, DAC MCP4822 3,3 V et buffers, DG409DY-E3 sous ±12 V. La stabilité, le choix réel des Zener (BZT52C2V7 au lieu de BZX85C2V7), la calibration et les niveaux restent à mesurer. Le filtre numérique demeure le chemin normal. Ne pas câbler directement à une entrée ADC non adaptée.

## PCB candidats
| Carte | Dimensions mm | Couches | Composants | Pastilles | Nets | Minimum espace cuivre observé |
|---|---|---|---|---|---|---|
| VCF | 78 × 58 | 6 | 73 | 228 | 50 | 0,209 mm |
| Séquenceur | 78 × 43 | 4 | 10 | 83 | 25 | 0,215 mm |
| Tranche | 91 × 99 | 4 | 80 | 294 | 82 | 0,210 mm |

Pistes 0,25 mm et vias 0,60/0,30 mm, géométrie nominale. Contrôle indépendant du fichier exporté : zéro incohérence pad/net, réseau disjoint, conflit de cuivre (<0,20 mm) ou de bord (<0,5 mm). Les zones GND ne sont pas remplies ni contrôlées. VCF : deux couches réservées aux plans de masse, quatre au routage. Le choix de six couches est provisoire (coût à arbitrer). Les routes automatiques sont candidates, nombreuses vias; optimiser boucles SSI2164, découplages, retours de courant, alimentation et SPI. Confirmer toutes empreintes, polarités, perçages mécaniques et références d'achat, notamment condensateur film et connectique. Pas d'ERC/DRC natifs : KiCad absent et installation réseau indisponible. Pas de simulation SPICE. Les tests sur cible restent nécessaires.

## Six PCB non routés
Backplane, face_maitre, facade_patch, cvio, usb_launchpad et looper_rp2350. Ne pas déduire leur existence des exports schéma. Les modules et connecteurs mécaniques doivent être figés, ainsi que l'interface audio numérique du VCF. Le contrôle RC2 reste bloquant pour la fabrication.
