# Correctif V4.4.2 — niveaux VCO et MIX

## Défaut corrigé

Les potentiomètres `Level` des tranches VCO 1 et VCO 2 utilisaient les mêmes
paramètres que les potentiomètres `VCO 1` et `VCO 2` de la tranche MIX.

Dans le jumeau, les deux représentations bougeaient ensemble. Sur la machine
physique, les deux canaux ADC auraient écrit alternativement la même valeur :
le potentiomètre resté immobile aurait pu reprendre la main après le déplacement
de l'autre.

## Architecture retenue

- Les tranches VCO ne possèdent plus de potentiomètre `Level`.
- Saw, Pulse et Sub sortent à un niveau numérique calibré fixe.
- Le niveau du VCO 1 dans le chemin normalisé est réglé par `MIX / VCO 1`.
- Le niveau du VCO 2 dans le chemin normalisé est réglé par `MIX / VCO 2`.
- Les paramètres sont renommés `MixVco1Level` et `MixVco2Level`.
- Une sortie VCO envoyée par un câble de patch n'est pas affectée par les
  niveaux du MIX.

## Prévention

La définition canonique refuse désormais qu'un même paramètre soit associé à
deux commandes analogiques physiques. L'audit V4.4.2 vérifie également que les
deux niveaux VCO sont présents uniquement sur la tranche MIX.

## Validation

- 124 commandes analogiques canoniques ;
- 82 interrupteurs ;
- aucun paramètre physique dupliqué ;
- tests C++ et Python réussis ;
- test DSP du jumeau réussi ;
- audit global : 71 contrôles réussis, aucun échec de cohérence.
