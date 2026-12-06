# Détection de patch par matrice 32 × 49 — V4.3

## Principe

Le câble de patch est un contact logique. Pour chaque source `S0…S31`, le firmware :

1. charge une image one-hot dans les quatre 74HC595 ;
2. verrouille cette image ;
3. attend 250 µs ;
4. capture en parallèle les 49 entrées des sept 74HCS165 ;
5. décale les 56 bits d'entrée tout en préparant la source suivante.

Une entrée à 0 signifie qu'elle est reliée à la source actuellement sélectionnée.

## Étages de sortie

Chaque bit de 74HC595 commande la gate d'un 2N7002. Le drain est relié à la pointe du jack à travers 1 kΩ, la source au 0 V patch et la gate possède un pull-down de 100 kΩ.

- bit à 1 : MOSFET passant, source sélectionnée ;
- bit à 0 : MOSFET bloqué, jack haute impédance ;
- `/OE` global : maintenu à 1 par 100 kΩ pendant le démarrage, puis activé par GPIO8 uniquement après chargement d'une image nulle.

La résistance de 1 kΩ limite le courant en cas de tension externe accidentelle et améliore le fan-out par rapport à 2,2 kΩ.

## Étages d'entrée

Chaque pointe d'entrée traverse 4,7 kΩ avant le nœud logique. Ce nœud possède :

- un pull-up de 82 kΩ vers 3,3 V ;
- 220 pF C0G vers la masse patch ;
- un BAT54S : pin 1 à la masse, pin 3 au nœud, pin 2 au 3,3 V ;
- une entrée de 74HCS165.

Les entrées sont actives à l'état bas. Les 74HCS165 sont retenus plutôt que des HC165 ordinaires afin de bénéficier d'entrées Schmitt et d'une meilleure immunité pendant les transitions lentes.

## Calculs utiles

Pour une entrée unique, en négligeant le RDS(on) du MOSFET :

```text
Vbas = 3,3 × (1 kΩ + 4,7 kΩ) / (82 kΩ + 4,7 kΩ + 1 kΩ)
     ≈ 0,214 V
```

Le seuil bas garanti le plus défavorable du 74HCS165 à 3,3 V est pris à 0,2 × VCC, soit 0,66 V. Avec plusieurs destinations sur une même source, le réseau reste sous cette limite jusqu'à environ quinze branches identiques. Ce plafond est très supérieur à l'usage attendu, mais doit être validé sur le prototype avec les vrais câbles et capacités parasites.

Le balayage complet dure environ 10 ms : 32 stabilisations de 250 µs auxquelles s'ajoutent les transferts SPI et le traitement. Avec trois trames stables, un branchement est validé en environ 30 à 40 ms.

## Topologies reconnues

| Câblage | Résultat |
|---|---|
| 1 sortie → 1 entrée | détecté |
| 1 sortie → plusieurs entrées | détecté, jusqu'au fan-out validé |
| plusieurs sorties → 1 entrée | conflit détecté, destination déconnectée |
| entrée → entrée sans sortie | non détectable |
| sortie → sortie sans entrée | non détectable |
| aucun câble | toutes les entrées restent hautes |

Les deux derniers cas ne créent pas de routage DSP. Ils doivent néanmoins être couverts par les essais de robustesse électrique.

## Chaînes SPI

### Sorties 74HC595

```text
ESP MOSI → CS_L → CS_H → AUX → LED tranche 0…13 → PATCH source 0…3
```

### Entrées 74HC165 / 74HCS165

```text
PATCH destination 6…0 → tranches 13…0 → UI → ESP MISO
```

Le firmware présente les données dans l'ordre logique `UI, tranches, destinations`. Le transfert SPI3 est full-duplex à 4 MHz. Le premier bit série D7 est reçu dans le bit 7 du byte SPI : aucune inversion logicielle n'est nécessaire et D0 correspond partout au bit 0.

## Broches ESP32-S3

| Signal | GPIO |
|---|---:|
| MOSI chaîne | 2 |
| MISO chaîne | 10 |
| Horloge commune | 4 |
| Latch 595 | 1 |
| `/PL` 165 | 9 |
| `/OE` sources patch | 8 |

Depuis la V4.4.1, GPIO42 est affecté à la liaison UART du LOOPER ; aucun GPIO ESP32-S3 ne reste libre.
