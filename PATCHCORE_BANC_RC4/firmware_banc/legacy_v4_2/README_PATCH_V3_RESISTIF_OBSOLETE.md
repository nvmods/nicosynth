# Firmware V3 - synthé modulaire numérique à patch physique

Cette version ajoute :
- décodage des câbles de patch par tension ID ;
- validation audio / modulation / gate ;
- routage DSP dynamique sans transporter le signal audio dans les câbles ;
- retour automatique au chemin par défaut lors du débranchement ;
- intégration aux canaux libres des CD74HC4067 de chaque tranche.

## Principe électrique

Sortie de patch :
`+3V3_PATCH -> R_ID 1 % -> TIP jack`
`SLEEVE -> DGND`

Entrée de patch :
`TIP -> 1 k -> PATCH_SENSE -> canal libre du CD74HC4067`
`PATCH_SENSE -> 100 k -> AGND`
`PATCH_SENSE -> 10 nF -> AGND`

Le firmware mesure PATCH_SENSE et identifie la source branchée.

## Limite du prototype

Le système est prévu pour un câble source -> destination.
Pour router une même source vers plusieurs destinations, utiliser deux jacks de sortie portant
le même ID, ou valider expérimentalement les câbles multiples : les pull-down en parallèle
modifient la tension d'identification.

## Fichiers principaux

- `patch_types.*` : types de signaux et identifiants.
- `patch_matrix.*` : décodage ADC et debounce.
- `graph_router.*` : table atomique des connexions.
- `audio.cpp` : exemple d'utilisation du graphe dans le rendu audio.

Avant fabrication, vérifier les plages de tension avec les résistances réellement achetées.
