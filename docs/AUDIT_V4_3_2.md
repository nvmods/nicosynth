# Audit V4.3.2 — matrice, DRUM/RHYTHM et Launchpad Mini Legacy

## Résultat global

- **82 contrôles réussis** ;
- **0 échec** ;
- **1 contrôle ignoré** : parsing complet des nouveaux schémas KiCad, car `kiutils` n'est pas installé dans l'environnement de génération.

## Launchpad vérifié

- protocole Legacy X-Y : grille 8 × 8, boutons latéraux et CC supérieurs ;
- disposition officielle confirmée : ligne supérieure `00h…07h`, ligne inférieure `70h…77h` ;
- filtrage USB Novation + nom produit Launchpad + interface MIDIStreaming ;
- endpoints MIDIStreaming **Bulk ou Interrupt**, selon la révision du périphérique ;
- transferts USB-MIDI IN/OUT par paquets de quatre octets ;
- pages DRUM, RHYTHM, SEQ et MIX ;
- motifs 4 × 16 avec accents ;
- retour LED avec nouvel essai automatique si la file USB est temporairement pleine ;
- reprise douce des paramètres continus : la façade reprend la main lorsque le potentiomètre rejoint ou franchit la valeur virtuelle ;
- restitution des overrides de commandes physiques au débranchement ;
- VBUS maintenu coupé jusqu'à l'installation du contrôleur Host et du client MIDI ;
- coupure et verrouillage de VBUS après activation de `/OC` ;
- GPIO42 laissé libre pour une future entrée MIDI UART.

## Matériel vérifié dans les générateurs

- GPIO19 = USB D- et GPIO20 = USB D+ ;
- résistances 22 Ω sur le fond de panier, près de l'ESP32-S3 ;
- petite carte USB Host distincte derrière la face maître ;
- TPS2051B : pin 1 OUT, 2 GND, 3 `/OC`, 4 EN, 5 IN ;
- USBLC6-2SC6 : pins 1/6 I/O1, 2 GND, 3/4 I/O2, 5 VBUS ;
- `/OC` transmis par la broche 12 du connecteur de façade patch ;
- `/OC` lu par D1 du dernier 74HCS165, soit le bit logique 49 ;
- `/OE` commun aux registres critiques `/CS ADC`, `AUX` et sélection PATCH ;
- pull-downs de démarrage sur `AUX_SEL0`, `AUX_SEL1` et `AUX_ENGAGE` ;
- découpe USB-A 14,5 × 7,2 mm ajoutée à la face MASTER.

## Tests exécutés

- tests C++ du protocole Legacy, de l'état de performance et de la reprise douce ;
- tests C++ DRUM/RHYTHM ;
- sept tests Python du modèle matriciel ;
- cinq tests Python DRUM/RHYTHM ;
- neuf tests Python d'intégration Launchpad ;
- contrôle de syntaxe des fichiers C++ orientés ESP32 avec des stubs ESP-IDF et `-Wall -Wextra -Werror` ;
- contrôle de syntaxe JavaScript du banc Web MIDI et du jumeau ;
- exécution Node du moteur DSP du jumeau : presets, paraphonie, patch, drums et priorité externe ;
- audit canonique complet : **82 réussites, 1 contrôle ignoré, aucun échec**.

## Points non validés dans cet environnement

- compilation complète ESP-IDF pour la cible ESP32-S3 : `idf.py` et PlatformIO ne sont pas disponibles ;
- génération et ouverture des sept schémas KiCad : `kiutils==1.4.8` n'est pas disponible ;
- énumération et retour LED sur un Launchpad physique MK1/MK2 ;
- intégrité de la paire USB interne et comportement ESD sur PCB réel ;
- seuil et temps de réaction `/OC` sur prototype ;
- empreinte mécanique finale du connecteur USB-A.

Ces validations restent obligatoires sur un prototype avant fabrication définitive.
