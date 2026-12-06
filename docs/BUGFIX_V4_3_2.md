# Passe de correctifs sur la V4.3.2

Revue complète : compilation, tests, audit, et relecture ciblée de la détection
matricielle et de l'ordonnancement des tâches.

État de départ : l'audit du projet passait déjà **82 contrôles sur 82**, mais il
vérifie la cohérence des données, pas le comportement à l'exécution. Cinq
défauts sont passés au travers.

---

## 1. Tampons SPI non alignés — bloquant au démarrage

`shift_bus::exchange_locked()` déclarait ses tampons ainsi :

```cpp
std::array<uint8_t, hw::kShiftTransferBytes> tx{}, rx{};
```

Sur la pile, un `std::array<uint8_t>` est aligné sur **un octet**. Or le bus est
initialisé avec `SPI_DMA_CH_AUTO`, et ESP-IDF exige un `rx_buffer` aligné sur
32 bits et adressable par le DMA. `spi_device_polling_transmit()` renvoie
`ESP_ERR_INVALID_ARG`, que `ESP_ERROR_CHECK` transforme en `abort()`.

**Conséquence : la carte redémarre en boucle au tout premier échange**, avant
même d'avoir sorti un son. C'est le genre de panne qu'on met une soirée à
diagnostiquer parce qu'elle ressemble à un problème d'alimentation.

Corrigé par `alignas(4)` et un passage en `static` — les tampons faisaient
44 octets de pile à chaque appel, dans une fonction appelée toutes les
250 microsecondes.

## 2. La tâche de patch affamait le cœur 1

`esp_rom_delay_us()` est une **attente active** : elle ne rend jamais la main à
l'ordonnanceur. La boucle de balayage enchaînait 32 sources × 250 µs, soit
**8 ms d'affilée à la priorité 10**, puis 2 ms de repos.

Toutes les tâches de priorité inférieure sur le cœur 1 en subissaient les
conséquences :

| Tâche | Priorité | Cadence réelle |
|---|---|---|
| `seq_ui` (LED de pas, poussoirs) | 9 | ~1/5 de la cadence prévue |
| `launchpad_ui` | 7 | idem |
| `telemetry` | 7 | idem |
| `ui` (encodeur, transport) | 4 | idem |

Le séquenceur aurait paru mou et le Launchpad aurait accusé un retard visible.

Corrigé en rendant la main tous les huit sources (`vTaskDelay(1)`), ce qui
ramène l'attente active à 2 ms par tranche de balayage. La trame complète passe
de 10 ms à environ 14 ms — sans effet perceptible sur la détection, qui demande
de toute façon trois trames concordantes.

Effet de bord bénéfique : le temps de stabilisation avant la capture suivante
passe de 250 µs à plus d'une milliseconde aux frontières de tranche, ce qui
**augmente** la marge plutôt que de la réduire.

## 3. `size_t` non qualifié sans `<cstddef>`

Huit fichiers utilisaient `size_t` sans inclure `<cstddef>`. La chaîne de
compilation ESP-IDF le fournit indirectement aujourd'hui, mais c'est une
dépendance fortuite : la moindre réorganisation d'en-têtes casse la
compilation. Corrigé dans les huit.

## 4. Indexation hors bornes possible sur les overrides

`Switch::Count` sert de valeur de remplissage dans plusieurs tables de la
surface Launchpad — `drum_controls[4]` par exemple. Un appel à `toggle()` ou
`effective()` avec cette valeur indexait `overrides[]` **hors bornes**, sur un
tableau de `std::atomic<int8_t>` : corruption silencieuse de la mémoire voisine
plutôt que plantage franc.

Le chemin actuel ne l'atteint pas — `row == 4` est routé ailleurs — mais rien ne
l'empêche. Garde ajoutée dans les trois accesseurs.

## 5. Carte analogique infabricable

Le MCP4822 est dessiné sur la carte analogique avec ses broches `SCK`, `SDI` et
`/CS` étiquetées `SPI_SCLK`, `SPI_MOSI` et `CVDAC_CS`. **Aucun connecteur
n'amenait ces signaux sur la carte.** Les trois nets n'avaient qu'une seule
occurrence dans toute la feuille : le DAC n'aurait reçu ni horloge, ni donnée,
ni sélection.

Connecteur `Conn_01x06` ajouté au générateur (SPI_SCLK, SPI_MOSI, CVDAC_CS,
+5V, AGND, DGND).

---

## Deux points de méthode

**Les schémas KiCad n'étaient pas dans l'archive.** Le dossier `kicad/` ne
contenait qu'un README expliquant comment les générer. C'est défendable pour
éviter une fabrication accidentelle, mais ça veut dire que **personne ne les
avait ouverts** — et c'est exactement pour ça que le défaut n° 5 n'avait pas été
vu. Les sept schémas sont maintenant générés et vérifiés : parenthèses
équilibrées, aucune référence en double, 402 symboles sur la seule façade de
patch.

**Le test `test_launchpad_legacy.cpp` semblait cassé.** Il ne l'était pas : il
manquait simplement ses unités de compilation à l'édition de liens. Un script
`tests/build_and_run.sh` lance désormais l'ensemble avec les bonnes lignes.

## Ce qui a été vérifié et qui va bien

- Ordre des deux chaînes 595 et 165, et alignement de l'octet de bourrage.
- Séquencement du balayage : la capture précède le changement d'image de sortie,
  donc `patch_step(next)` lit bien l'état de la source courante.
- Table des 49 destinations : identique à `machine.py` **et** au CSV, avec un
  `static_assert` sur sa taille.
- Détection de conflit : une destination vue basse sous plusieurs sources est
  déconnectée par sécurité, et une entrée collée au zéro l'est aussi.
- Bornes des tables de la surface Launchpad (`kMixParams[8]`, `kEucLength[4]`,
  `kRhythmMutes[4]`) : toutes correctes.
- Ordre d'initialisation SPI : `analog::init()` est bien appelé depuis
  `controls::init()`, après `spi_bus_initialize(SPI2_HOST)`. Le bus 595/165
  vit sur SPI3, sans collision.
- Reconstruction de la phase sous horloge externe dans le séquenceur.

## Ce qui reste à faire et que je ne peux pas vérifier

1. **Rien n'a tourné sur silicium.** Tout est vérifié à la compilation
   (`-Wall -Wextra`, propre), par les tests unitaires et par audit statique.
2. Le temps de stabilisation de 250 µs reste une hypothèse : 82 kΩ × 220 pF
   donne 18 µs, mais la capacité d'un câble d'un mètre et le nombre de
   destinations en parallèle sont à mesurer au banc.
3. L'empreinte du connecteur USB-A doit être confrontée à la référence
   réellement achetée, comme le note déjà le README du dossier KiCad.
