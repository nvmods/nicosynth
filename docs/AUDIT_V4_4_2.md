# Audit V4.4.2

La V4.4.2 reprend l'audit V4.4.1 et ajoute le contrôle de cohérence des
commandes physiques.

## Résultat

- 71 contrôles réussis ;
- 0 échec de cohérence ;
- 2 avertissements ;
- 4 points encore bloquants avant fabrication du LOOPER/CV I/O.

## Correctif VCO/MIX validé

- 124 commandes analogiques au lieu de 126 ;
- suppression des deux potentiomètres `Level` des VCO ;
- paramètres `MixVco1Level` et `MixVco2Level` présents uniquement sur le MIX ;
- aucune association de paramètre dupliquée entre deux organes physiques ;
- sorties Saw, Pulse et Sub à niveau calibré fixe.

## Réserves déjà connues

1. Interface I²S PIO/DMA PCM1808/PCM5102A du LOOPER à terminer.
2. Schéma KiCad final de la carte LOOPER à produire et valider.
3. Conditionnement analogique et schéma KiCad CV I/O à finaliser.
4. Gabarit mécanique du TFT à confirmer sur la référence achetée.
