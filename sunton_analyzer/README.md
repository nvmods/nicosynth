# Sunton Synth Analyzer V4

Cible : Sunton ESP32-8048S070, 800x480, ESP32-S3, 8 Mo PSRAM.

## Fonctions du firmware de test

- réception UART 921600 bauds ;
- affichage simultané :
  - oscilloscope 512 points ;
  - spectre FFT 256 points / 64 barres ;
  - BPM, step, nombre de patchs, RMS et crête ;
- commande du moteur principal :
  - choix du tap audio ;
  - choix de la décimation / base de temps.

## Câblage

Sunton P4/P5 :
- GPIO17 = RX du Sunton <- TX GPIO47 du synthé ;
- GPIO18 = TX du Sunton -> RX GPIO48 du synthé ;
- GND commun.

Alimenter le Sunton en 5 V par sa propre branche. Ne pas l'alimenter par une sortie 3,3 V du synthé.

## Important : révision de carte

Les Sunton 7 pouces existent en révisions 1.0 et 1.1. Le brochage de l'écran est identique
pour ce projet, mais GPIO17/18 peuvent aussi être associés à l'amplificateur audio/touch suivant
la révision. Le firmware Analyzer n'utilise ni le son embarqué ni l'interruption tactile.

## PlatformIO

Ouvrir ce dossier dans VSCode / PlatformIO, puis Build et Upload.
Le fichier `boards/sunton_s3.json` configure 16 Mo de flash et la PSRAM OPI.
