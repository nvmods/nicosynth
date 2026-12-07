# Refonte tranche – candidat, NON FABRICABLE

Projet isolé du RC4 actif. Ouvrir `tranche.kicad_pro`. Ne pas remplacer les panneaux RC4 ni produire de Gerber.

## Réalisé
- 119 composants réimplantés, 100 × 100 mm, 4 couches, brochage et netlist d'origine conservés.
- J1 bus à gauche, J3 potentiomètres à droite, ADC/MUX en haut, alimentation à gauche au centre, switches et LEDs en bas de part et d'autre, patch au centre bas (4 groupes), J8 en bas.
- Tous les anciens segments/vias supprimés. 48 nouvelles liaisons locales directes sur F.Cu entre connecteurs et réseaux RC/LED, contrôlées géométriquement contre les rectangles de pads candidats. Aucun routage global effectué.
- Zone GND In1.Cu conservée non remplie. Réserver In1.Cu exclusivement au plan de masse ; F.Cu/B.Cu signaux et In2.Cu alimentation/signaux si nécessaire. Les références sont provisoirement en F.Fab ; la sérigraphie finale doit être replacée.

## Avant le routage complet
1. Vérifier les empreintes exactes selon les références BOM. Remplacer les empreintes synthétiques avec les bibliothèques KiCad et contrôler pad par pad. Synchroniser le schéma (F8) et les descriptions ; contrôler les noms de nets et éviter toute déconnexion. Les 48 segments candidats peuvent devoir être ajustés/supprimés lors du remplacement des empreintes.
2. Vérifier connecteurs, orientation, insertion, fixation, séparation des rails, découplage et contraintes de fabrication. Les fixations n'ont pas été ajoutées faute de contraintes mécaniques confirmées.
3. Router d'abord MUX_COM, VREF et alimentations/découplage, puis SPI et registres, puis entrées et sorties. Garder In1.Cu sans pistes de signal, connecter GND des SMD via des vias de masse proches, remplir les zones (B). Vérifier retour de courant, bruit ADC, chutes de tension et accès mécaniques. Un routeur DSN/SES éventuel ne remplace pas ces vérifications.
4. ERC/DRC natifs KiCad, parité schéma/PCB et nettoyage sérigraphie. Ne pas ignorer les erreurs ; aucune libération de fabrication avant contrôle complet.

Ce dossier ne remplace pas `kicad/tranche` ni les bancs/panneaux. Les données géométriques proviennent des empreintes candidates d'origine, pas des empreintes officielles validées. Aucun DRC natif exécuté ici.
