# V4.2 → V4.3 — remplacement de l'identification résistive

| Élément | V4.2 | V4.3 |
|---|---|---|
| Identification | tension analogique et R-ID | balayage logique 32 × 49 |
| Sorties de patch | résistances codées | 4 × 74HC595 + 32 × 2N7002 |
| Entrées de patch | MUX + ADC | 7 × 74HCS165 |
| Canaux MUX disponibles | 12 commandes + 4 jacks | 16 commandes |
| Temps de détection | dépend du RC et décodage ADC | environ 30–40 ms avec anti-rebond |
| Une source vers plusieurs entrées | dépend des tolérances analogiques | fonctionnement natif, fan-out borné |
| Plusieurs sorties sur une destination | ambiguïté de tension | conflit explicite |
| Ressource ESP32 | ADC + commandes de pull-down | SPI3 full-duplex + GPIO `/OE` |

Les anciens schémas et documents résistifs sont conservés dans les dossiers `legacy_v4_2` et `kicad_legacy_v4_2_resistif`, mais ne doivent plus servir à fabriquer la machine.
