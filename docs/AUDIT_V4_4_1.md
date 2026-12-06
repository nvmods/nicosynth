# Audit complet V4.4.1 — LOOPER TFT 3,5 pouces et CV I/O

## Résultat global

- **69 contrôles réussis** ;
- **0 échec de cohérence** ;
- **2 avertissements fonctionnels** ;
- **4 points bloquants avant fabrication définitive**.

La définition canonique comporte maintenant :

| Ressource | V4.4.1 |
|---|---:|
| Tranches | 16 |
| Sources de patch | 36 |
| Destinations de patch | 57 |
| Commandes analogiques | 126 |
| Interrupteurs | 82 |
| 74HC595 de sélection des sources | 5 |
| 74HCS165 de lecture des destinations | 8 |

La capacité des `/CS` ADC est désormais entièrement utilisée : 16 tranches sur 16. GPIO42 est affecté au lien UART vers le LOOPER ; il ne reste plus de GPIO ESP32-S3 libre.

## Corrections appliquées au LOOPER

### Moteur

- commandes inter-cœurs transférées par boîtes aux lettres atomiques ;
- fin correcte d'un enregistrement libre au second appui sur Record ;
- durée réelle conservée au lieu d'utiliser toute la capacité du tampon ;
- suppression du doublage du signal sec en Record et Overdub ;
- lecture 0,5× à 2× ;
- inversion et demi-vitesse ;
- interpolation linéaire ;
- fondu de raccord limité à 50 ms ou 10 % de la boucle ;
- snapshots atomiques pour l'écran ;
- commande Save mise en file sans bloquer le cœur audio.

### Mémoire

L'ancien tampon de 100 000 échantillons × 4 pistes occupait réellement 800 000 octets. Il dépassait les 520 KiB de SRAM interne du RP2350 avant même de compter les piles, le programme et les DMA.

La cible retenue utilise le PGA2350 A4 et sa PSRAM :

```text
48 000 échantillons/s × 18 s × 4 pistes × 2 octets
= 6 912 000 octets
= environ 6,59 MiB
```

Un mode de repli sans PSRAM conserve 40 000 échantillons par piste, soit 320 000 octets et environ 0,83 seconde par piste.

## Écran 3,5 pouces

Le choix est **validé au niveau architecture** : TFT ST7796S 480×320 en SPI, paysage, sur une face LOOPER de 36 HP.

Le pilote :

- utilise SPI1 à 40 MHz ;
- ne réserve aucun framebuffer complet de 307 200 octets ;
- dessine uniquement les zones modifiées ;
- rafraîchit l'interface à 12,5 Hz sur le cœur non audio ;
- affiche les quatre états, progressions, niveaux, durée, Sync/Free, sens et vitesse ;
- réserve GP8/GP9 pour un tactile I²C futur sans l'activer.

La face générée prévoit un contour de module de 92,44×61 mm et une fenêtre de 74,5×50 mm. Ces dimensions restent indicatives jusqu'à présentation physique de la référence achetée.

## Corrections appliquées au CV I/O

- les quatre entrées sont maintenant `CvInA..D`, toutes de type **Modulation** ;
- l'ancienne fausse entrée « Audio In » a été supprimée : le MUX et le MCP3208 ne sont pas audio-rate ;
- les quatre modes unipolaires/bipolaires sont consommés ;
- les atténuations In A/B/C sont actives ;
- le quantificateur 1 V/octave fonctionne par pas de demi-ton ;
- les quatre sorties partagées entre tâches utilisent des atomiques ;
- deux MCP4822 fournissent les quatre sorties ;
- les quatre vraies entrées CV sont lues en priorité à chaque cycle ;
- seulement deux tranches de potentiomètres sont balayées à chaque cycle, en rotation, afin de ne plus parcourir inutilement 256 positions MUX.

Cette optimisation améliore nettement la réactivité des notes et modulations externes. Le CV I/O reste néanmoins un système de contrôle, pas une interface audio.

## Correction de façade CV I/O

La première passe V4.4 montrait seulement les huit prises logiques de la matrice, ce qui pouvait faire croire qu’elles transportaient directement les tensions ±5 V. La face V4.4.1 corrigée occupe **32 HP** et affiche maintenant 16 prises : huit vertes pour les véritables entrées/sorties CV et huit jaunes/bleues pour le patch logique.

Les perçages exportés distinguent `cv_physical_in`, `cv_physical_out`, `jack_out` et `jack_in`. Le fichier `cvio_front_ports.csv` décrit les quatre niveaux de chaque canal.

## Matrice et ressources

- matrice étendue de 32×49 à **36×57** ;
- source 36 vérifiée : `CvInD`, type Modulation ;
- 57 bindings de destinations contrôlés par `static_assert` ;
- aucune broche ESP32-S3 dupliquée ;
- flash/PSRAM, USB Host et UART de programmation préservés ;
- chaîne d'entrée : 25 octets ;
- chaîne de sortie : 24 octets ;
- bit libre 57 utilisé pour le retour de surintensité USB Launchpad.

## Jumeau numérique

Les faces LOOPER et CV I/O sont présentes. La matrice virtuelle comprend 36 sources et 57 destinations. Les quatre entrées CV peuvent servir de sources de modulation dans le moteur navigateur.

Le LOOPER est représenté avec son TFT et ses commandes, mais son tampon audio RP2350/PSRAM n'est pas émulé dans l'AudioWorklet. Les algorithmes de boucle sont testés séparément en C++.

## Tests exécutés

- tests C++ du moteur de boucle ;
- tests C++ du calcul CV I/O ;
- compilation et exécution hôte du programme LOOPER ;
- 7 tests du modèle matriciel ;
- 5 tests DRUM/RHYTHM ;
- 9 tests Launchpad ;
- validation syntaxique de tous les générateurs Python ;
- validation syntaxique JavaScript ;
- test DSP Node du jumeau : presets initial, strict, paraphonique, patché, drums et remplacement externe.

Une compilation complète ESP-IDF et Pico SDK sur les cibles réelles n'a pas pu être exécutée dans l'environnement d'audit.

## Avertissements

1. La commande **Sauver** est transportée jusqu'au RP2350, mais le pilote microSD/FatFS n'est pas encore écrit.
2. Le jumeau représente l'ergonomie du LOOPER, pas encore son traitement audio complet.

## Bloquants avant fabrication

### 1. Audio réel du LOOPER

`adc_read_sample()` et `dac_write_sample()` sont encore des bouchons sur la cible. Il faut finaliser et tester le PIO/DMA I²S avec le PCM1808 et le PCM5102A. Le besoin d'horloge maître du PCM1808 doit être traité dans le schéma réel, pas supposé résolu par le simple bus I²S.

### 2. Schéma LOOPER

Le schéma KiCad final doit inclure le PGA2350, le TFT exact, l'ADC/DAC, les horloges, le front-end analogique, les connecteurs et l'alimentation. Le dossier actuel contient les contraintes, pas un schéma prêt à router.

### 3. Schéma et prototype CV I/O

Les valeurs d'AOP, résistances, clamps et filtres doivent être dimensionnées, simulées et testées. Les essais minimums sont : erreur ±12 V, charge capacitive, bruit, offset après chauffe et calibration −5/0/+5 V.

### 4. Mécanique du TFT

La découpe et les fixations doivent être recalées sur le module acheté. Les modules ST7796S 3,5 pouces ne partagent pas tous le même PCB, le même connecteur ni les mêmes trous.

## Sources techniques

- RP2350 : https://www.raspberrypi.com/documentation/microcontrollers/silicon.html#rp2350
- Pico SDK `hardware_psram` : https://www.raspberrypi.com/documentation/pico-sdk/hardware.html#hardware_psram
- PGA2350 : https://shop.pimoroni.com/products/pga2350
- TFT de référence : https://www.waveshare.com/3.5inch-capacitive-touch-lcd.htm
