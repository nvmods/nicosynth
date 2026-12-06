# Évolutions V4.4.1 → V4.4.2

## Correction VCO / MIX

Les potentiomètres `Level` des tranches VCO 1 et VCO 2 ont été supprimés.
Ils pointaient vers les mêmes paramètres que les commandes `VCO 1` et `VCO 2`
de la tranche MIX. Dans le jumeau, les deux boutons bougeaient ensemble ; sur la
machine physique, les deux ADC auraient écrit tour à tour la même valeur.

Les sorties Saw, Pulse et Sub des VCO sont désormais à niveau numérique calibré
fixe. Leur niveau dans le chemin normalisé est réglé uniquement depuis le MIX via
`MixVco1Level` et `MixVco2Level`. Le niveau d'une sortie VCO patchée reste fixe,
comme sur un module oscillateur classique.

Un contrôle automatique interdit maintenant qu'un même paramètre soit relié à
deux organes analogiques physiques.
