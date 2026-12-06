> **RC1 :** voir `../docs/CONSOLIDATION_V4_5_RC1.md` pour les corrections SPI, CV et le bypass analogique ; les descriptions V4.x ci-dessous sont historiques.

# Firmware principal ESP32-S3 — V4.4.2

Le firmware gère 16 tranches, 36 sources et 57 destinations. GPIO42 est affecté à l'UART unidirectionnel du looper ; il n'est plus disponible pour une entrée MIDI future.

Le looper reçoit trois types de trames : commandes `C`, transport `T` et paramètres `P`. Les réglages Longueur, Entrée, Fondu, Vitesse, Sync, Inverse, Demi-vitesse et Sauver sont actifs.

Le CV I/O traite quatre entrées de modulation et quatre sorties ±5 V/0…5 V. La quatrième entrée n'est pas audio-rate.
