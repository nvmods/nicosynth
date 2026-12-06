# Banc de validation de la matrice V4.3

Firmware ESP-IDF minimal pour tester la carte de façade 32 sorties × 49 entrées sans le reste du synthé.

## Connexions

| Signal | GPIO ESP32-S3 |
|---|---:|
| SER 74HC595 | 2 |
| Q7 74HCS165 | 10 |
| CLK commun | 4 |
| RCLK 74HC595 | 1 |
| `/PL` 74HCS165 | 9 |
| `/OE` 74HC595 | 8 |

Le moniteur série affiche les couples `source -> destinations` ainsi que les destinations vues sous plusieurs sources.

```bash
idf.py set-target esp32s3
idf.py build flash monitor
```
