# Écran LOOPER 3,5 pouces SPI — décision V4.4.1

## Choix retenu

Le LOOPER passe d'un petit afficheur à un **TFT 3,5 pouces ST7796S**, 480×320, monté en paysage. La face dédiée passe à **36 HP** : le module écran occupe la partie gauche et les quatre faders de piste restent accessibles à droite.

Référence mécanique de travail : module 92,44×61 mm, zone active voisine de 73,44×48,96 mm et fenêtre de façade 74,5×50 mm. Ces dimensions sont indicatives : la découpe finale et les trous de fixation doivent être recalés sur le module réellement acheté.

## Pourquoi ce format est pertinent

- quatre pistes visibles simultanément ;
- barre de progression suffisamment longue pour chaque boucle ;
- affichage clair des états `REC`, `DUB`, `PLAY`, `STOP` et `EMPTY` ;
- place pour durée, Sync/Free, Forward/Reverse, vitesse et niveaux ;
- aucun besoin de menus tactiles pour les fonctions essentielles.

Le tactile I²C est seulement réservé sur GP8/GP9. Il n'est pas activé en V4.4.1 afin de garder une interface physique prévisible et de ne pas rendre le projet dépendant d'un contrôleur tactile particulier.

## Charge d'affichage

Un framebuffer RGB565 complet consommerait **307 200 octets**, ce qui est inutile et trop coûteux avec l'audio. Le pilote dessine directement les rectangles modifiés via SPI1 à 40 MHz.

Une trame pleine représente environ **61,44 ms** de données brutes à 40 MHz. Elle n'est envoyée qu'à l'initialisation. En fonctionnement, seules les zones d'état, les barres de progression, les niveaux et le pied de page sont rafraîchis à 12,5 Hz sur le cœur interface. Le cœur audio reste séparé sur le second cœur du RP2350.

## Brochage PGA2350

| Fonction | GPIO |
|---|---:|
| UART RX depuis ESP32-S3 | GP5 |
| LED pistes 1…4 | GP6/7, GP10/11, GP12/13, GP14/15 |
| Tactile SDA/SCL réservé | GP8/9 |
| TFT DC/CS | GP24/25 |
| TFT SCK/MOSI | GP26/27 |
| TFT Reset/Backlight | GP28/29 |

Le TFT n'utilise pas MISO. Une éventuelle microSD ne doit pas être ajoutée au hasard sur le même connecteur : son bus, son `/CS` et ses pointes de courant doivent être définis avec la carte réellement achetée.

## Mémoire du looper

La cible de 18 secondes × 4 pistes × 48 kHz × 16 bits demande **6 912 000 octets**, soit environ **6,59 MiB**. Elle tient dans les 8 MB de PSRAM du PGA2350 A4, mais pas dans les 520 KiB de SRAM interne du RP2350. Le firmware utilise donc `hardware_psram` et `psram_or_malloc`, avec un repli de 40 000 échantillons par piste, soit 320 000 octets et environ 0,83 seconde par piste.

## Conditions avant usinage

1. Acheter ou choisir la référence exacte du TFT.
2. Mesurer le PCB, la zone active, l'épaisseur, la position du connecteur et les trous.
3. Imprimer la face à l'échelle 1:1 et présenter physiquement l'écran et les faders.
4. Vérifier que la nappe ou le connecteur ne rencontre pas les glissières des faders.
5. Valider le contraste et l'orientation du contrôleur ST7796S ; certains modules nécessitent une variante de `MADCTL` ou du mode inversion.

Le format 3,5 pouces est donc **retenu**, mais le fichier de façade actuel reste un gabarit de conception et non un plan d'usinage final.
