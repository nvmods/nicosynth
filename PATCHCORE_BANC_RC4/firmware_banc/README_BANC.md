# Firmware banc (2 cartes, 16 rôles logiques)

**Version candidate non compilée ESP-IDF.** Ne pas flasher `../firmware/` (version machine 16 tranches) sur le banc. Ne pas flasher `firmware_banc/` sur la machine complète.

Avec les dix ponts et les deux tranches câblées exactement comme dans `../docs/CABLAGE_BANC_BASE.csv`, le bus série contient 7 registres OUT et 5 registres IN. Les trames font 8 octets (DMA aligné), contre 36 sur la machine. L'horloge de banc est à 1 MHz. Le logiciel conserve 16 emplacements logiques et les ID du patch. Les ADC absents ne sont pas interrogés, leurs switches et entrées patch sont masqués ; le /CS ADC est traduit vers la position physique 0 ou 1. Les sources de patch absentes sont ignorées et l'OC USB du dernier module est remappé au bit réservé logique. Les entrées CV absentes sont initialisées à mi-échelle. Les modules DSP non présents physiquement continuent d'exister en logiciel. Le test de chaque fonction dépend de leurs réglages par défaut et des commandes virtuelles existantes.

Dans une console ESP-IDF compatible ESP32-S3 (ESP-IDF avec drivers esp_driver_i2s, esp_driver_spi, esp_driver_gpio, esp_driver_uart ; utiliser la version de développement validée pour le projet) :

```text
cd PATCHCORE_BANC_RC4
python outils/choisir_profil.py VCO1 MIX
cd firmware_banc
idf.py set-target esp32s3
idf.py build
idf.py -p COMx flash monitor
```

Remplacer COMx par le port UART0 réel (adaptateur logique 3,3 V, TX/RX croisés, masse commune, ne pas injecter son alimentation dans la carte déjà alimentée). BOOT/RESET selon la carte. Sous Linux, remplacer COMx par /dev/ttyUSBx. Aucune compilation ou flash automatique n'est exécutée par le configurateur.

Pour changer de rôle, couper les alimentations, changer les commandes / extensions (aucune commande en parallèle), sélectionner les deux rôles, recompiler et reflasher. Les deux tranches restent physiquement dans DIST0 J2 et J3. Les commandes `--liste` et `--help` affichent les profils et les options. `--usb-valide` ne doit être utilisé qu'après le contrôle de l'OC (voir recette) ; l'alimentation USB n'est pas activée par défaut. Un retour OC manquant peut apparaître haut via le pull-up : **le logiciel ne peut pas prouver que le faisceau est présent**.

Tests hôte : `python tests/test_banc.py` depuis la racine (Python 3 et g++ requis). Ce test compile les fonctions d'encodage/décodage et vérifie les ponts sur les netlists. Aucun test de temporisation électrique, de DMA ESP32 ou d'émission audio n'en découle.
