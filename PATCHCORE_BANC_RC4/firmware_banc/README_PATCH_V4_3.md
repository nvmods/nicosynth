# Scanner de patch V4.3

Le scanner fonctionne par trames : une source est tirée à la masse, les sept 74HCS165 capturent les destinations basses, puis la source suivante est préparée pendant le même transfert SPI.

Le firmware accepte naturellement une source vers plusieurs destinations. Si une destination est observée pendant le passage de plusieurs sources, elle est marquée en conflit et déconnectée du graphe DSP.

Paramètres principaux dans `config.h` :

```cpp
kPatchSources = 32;
kPatchDestinations = 49;
kPatchSourceBytes = 4;
kPatchDestBytes = 7;
```

Le temps de stabilisation est de 250 µs et la validation demande trois trames identiques.


## Correctif DRUM / RHYTHM V4.3.1

- `Accent` pilote maintenant une vraie vélocité de percussion et l'ouverture des hats accentués.
- `x2`, `/2` et `Swing` modifient réellement l'horloge euclidienne.
- un trigger externe remplace strictement la normalisation RHYTHM de la voix concernée.
- les hats ouverts et fermés disposent d'enveloppes séparées pour que `Choke` soit audible.
