# Firmware V4.3.2

## Évolution principale

Le moteur DSP et les identifiants `SourceId` / `DestinationId` sont conservés. La couche physique de détection est remplacée par une matrice numérique 32 × 49.

## Fichiers concernés

- `config.h` : dimensions, octets de chaînes et GPIO ;
- `shift_bus.cpp` : échange SPI3 full-duplex des 74HC595/165 ;
- `patch_matrix.cpp` : balayage, anti-rebond, conflits et compatibilité de type ;
- `control_bus.cpp` : seize commandes analogiques possibles par tranche ;
- `graph_router.*` : routage du graphe vers le moteur audio.

## Pipeline de balayage

`patch_step(next_source, captured)` capture d'abord les 74HCS165 pendant que la source courante est encore active. Le transfert SPI prépare ensuite l'image suivante, qui n'est appliquée qu'au front de latch. Cette organisation évite une transaction supplémentaire par source.

## Sécurité et cohérence

- `/OE` du patch est inhibé au boot par un pull-up matériel et GPIO8 ;
- l'image initiale des 74HC595 est entièrement nulle ;
- une destination vue sous plusieurs sources est déconnectée ;
- un type de signal incompatible est refusé ;
- les changements ne sont appliqués qu'après trois trames identiques ;
- la dernière étape d'une trame remet toutes les sources en haute impédance.

## Limite connue

Le système détecte les liaisons comportant au moins une sortie et une entrée. Un câble entrée–entrée ou sortie–sortie seul ne produit aucune information exploitable. Il ne doit pas créer de routage, mais sa robustesse électrique doit être testée.


## Correctif DRUM / RHYTHM V4.3.1

- `Accent` pilote maintenant une vraie vélocité de percussion et l'ouverture des hats accentués.
- `x2`, `/2` et `Swing` modifient réellement l'horloge euclidienne.
- un trigger externe remplace strictement la normalisation RHYTHM de la voix concernée.
- les hats ouverts et fermés disposent d'enveloppes séparées pour que `Choke` soit audible.

## Surface Launchpad Mini Legacy V4.3.2

- client de classe USB-MIDI Host spécifique aux périphériques Novation dont le nom contient `Launchpad` ;
- protocole Legacy X-Y séparé dans `launchpad_legacy.*` ;
- pages DRUM, RHYTHM, SEQ et MIX dans `launchpad_surface.*` ;
- état de performance isolé du DSP dans `performance_control.*` ;
- VBUS activé seulement après installation du contrôleur Host et du client MIDI ;
- surintensité `/OC` lue sur le bit logique 49 de la chaîne 74HCS165 et verrouillant VBUS à l'arrêt ;
- restitution automatique des interrupteurs physiques lors du débranchement.

Le pilote n'accepte volontairement pas encore un clavier MIDI générique. GPIO42 reste réservé à cette évolution future.
