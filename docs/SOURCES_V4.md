# Sources matérielles utilisées pour l'extension V4

- Makerfabs Wiki - Sunton ESP32-S3 5/7 inch:
  https://wiki.makerfabs.com/Sunton_ESP32_S3_5_7_inch_IPS_with_Touch.html

- ESP3D - ESP32-8048S070C pinout:
  https://esp3d.io/esp3d-tft/version_1x/hardware/esp32-s3/sunton-70-8048/

- Harald Kreuzer - PlatformIO / Sunton 7 inch:
  https://www.haraldkreuzer.net/en/news/getting-started-sunton-esp32-s3-7-inch-display-lovyangfx-and-lvgl

- Arduino_GFX wiring/timing example:
  https://forum.arduino.cc/t/7-esp32-touchscreen-documentation/1174070

Le code cible le modèle ESP32-8048S070 800x480. Vérifier la révision physique 1.0/1.1
avant de câbler GPIO17/18.

## Détection matricielle V4.3

- Nexperia — 74HC595 / 74HCT595, registre série-parallèle à sorties 3 états :
  https://assets.nexperia.com/documents/data-sheet/74HC_HCT595.pdf

- Nexperia — 74HCS165, registre parallèle-série à entrées Schmitt :
  https://assets.nexperia.com/documents/data-sheet/74HCS165.pdf

- Nexperia — BAT54S, double diode Schottky série utilisée pour le clamp :
  https://assets.nexperia.com/documents/data-sheet/BAT54S.pdf

- Nexperia — 2N7002, MOSFET N 60 V utilisé en open-drain :
  https://assets.nexperia.com/documents/data-sheet/2N7002.pdf

Le pinout BAT54S retenu est : pin 1 = A1 vers masse, pin 3 = K1/A2 vers le nœud logique, pin 2 = K2 vers +3,3 V.
