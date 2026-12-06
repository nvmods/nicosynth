# Refonte tranche – candidat routé, NON FABRICABLE

Ouvrir `tranche.kicad_pro` dans ce dossier. Le RC4 actif et les panneaux existants restent inchangés.

## État du routage
- 119 composants, 424 pastilles, 108 réseaux ; implantation 100 × 100 mm conservée.
- 1368 segments, 243 vias traversants de 0,6/0,3 mm. Pistes de 0,25 mm ; espacement géométrique contrôlé à 0,20 mm sur F.Cu, In2.Cu et B.Cu.
- In1.Cu réservé à GND ; zone non remplie. 69 raccordements de pastilles SMD au plan ; 51 fanouts de signaux préparés sur les circuits encombrés.
- Aucun échec de routage, aucune violation géométrique ni discontinuité de réseau détectée par les contrôles maison ; continuité GND conditionnelle au remplissage effectif de la zone. Voir routing_report.json. Ce résultat ne remplace pas le DRC natif.

## Validation à effectuer
1. Ouvrir le PCB, remplir les zones (B) et lancer le DRC natif (Inspecter > Contrôle des règles de conception). Exporter le rapport complet, avec parité schéma/PCB si disponible.
2. Vérifier les empreintes exactes selon les références BOM : les géométries restent les empreintes synthétiques initiales. Remplacer et synchroniser avec les empreintes officielles ; revalider les pistes après toute modification.
3. Optimiser les angles à 45°, les courants de retour et les pistes d'alimentation selon les courants réels ; vérifier le découplage et la sensibilité de l'ADC. Contrôler les vias en impasse, la sérigraphie et les fixations mécaniques. Les références sont provisoirement en F.Fab.
4. ERC/DRC natifs et contrôle mécanique avant toute fabrication. Aucun Gerber ni panneau régénéré.

Ne pas fabriquer sur la seule foi du contrôle géométrique. Aucun DRC KiCad natif n'a été exécuté dans cet environnement.
