# NicoSynth Performance R02-PB PWM — montage protoboard économique

**Cette version remplace le guide protoboard R01 à MCP4728.** Plus aucun DAC externe à acheter. Le CM1A acheté séparément gère toujours le pitch et le gate. Les quatre sorties CV de modulation proviennent de quatre canaux PWM matériels du DevKit ESP32-S3, filtrés et amplifiés par le MCP6004 existant. Les sources PCB originales et le mode firmware MCP4728 restent disponibles ; ne pas confondre les variantes.

Plan PDF A4 (17 pages), CSV et générateur : proposition de prototype à câbler et éprouver, **pas** un montage testé sur matériel.

## Implantation

Utiliser une plaque à pastilles indépendantes (ni breadboard ni bandes de cuivre) de 100 × 160 mm, pas de 2,54 mm, avec au moins 36 × 56 pastilles utiles. Le PDF donne une implantation recto à l'échelle 1:1, cinq vues miroir côté soudures, un schéma électrique des filtres, une nomenclature et 145 fils à cocher avec 4 rails. Choisir le coin supérieur du plan et reporter les coordonnées avant de retourner la plaque. Contrôler le trait étalon de 25,4 mm à l'impression (100 %, pas « ajuster »). Utiliser exclusivement des fils isolés pour les liaisons point à point et des fils étamés pour les quatre rails indiqués. Pas de connexion aux croisements.

Le DevKit retenu est précisément l'ESP32-S3-DevKitC-1 44 broches officiel, avec deux rangées au pas de 2,54 mm et un entraxe de 22,86 mm entre elles. Vérifier l'exemplaire réel avant de souder les supports. Les breakouts, l'OLED, les jacks et les boutons sont déportés et câblés par étiquette. Le TPS2051B SOIC-8 se monte sur un adaptateur DIP300 mil, les deux autres CI sur supports DIP14.

## Quatre CV PWM, pas de DAC

| Sortie | CC MIDI | GPIO | Broche ESP32 | Filtre | Rappel |
|---|---:|---:|---|---|---|
| CV1 | 1 | 18 | J1.11 | R26/R27, C8/C9 | R34 |
| CV2 | 74 | 21 | J3.18 | R28/R29, C10/C11 | R35 |
| CV3 | 71 | 1 | J3.4 | R30/R31, C12/C13 | R36 |
| CV4 | 11 | 2 | J3.5 | R32/R33, C14/C15 | R37 |

Pour chaque voie : deux R de 4,7 kΩ en série et deux C de 100 nF X7R ou film (un à la jonction puis un à la sortie, vers GND), une R de 100 kΩ du GPIO à GND **avant** les 4,7 kΩ. Entrée non-inverseuse du MCP6004 à la sortie du filtre ; gain 1 + 4,99 kΩ / 10 kΩ = 1,499 ; 1 kΩ série vers le jack. Le rappel décharge le filtre quand le GPIO est haute impédance (au démarrage / reset) ; PWM initialisé à zéro. Total ajouté : 8 R 4,7 kΩ, 4 R 100 kΩ et 8 C 100 nF, le breakout DAC et son connecteur JDAC sont supprimés.

LEDC basse vitesse, APB 80 MHz, 19 kHz cible, résolution 12 bits, codes 0..4095. Mise à jour à 5 ms, sans transaction I2C de DAC. Les CC MIDI sont 7 bits ; la résolution PWM n'est pas une garantie de précision analogique. À 3,3 V idéal, sortie nominale à vide ~0–4,95 V (moins en charge). Modèle RC idéal : ondulation maximale ~1,94 mV crête-à-crête après gain 1,499 et établissement à 1 % ~5,87 ms, plus jusqu'à 5 ms de rafraîchissement firmware. Tolérances, bruit, swing, câblage, charge et perturbations ne sont pas modélisés. À vérifier à l'oscilloscope ; cette version ne vise ni le pitch 1V/oct, ni l'audio, ni les modulations rapides.

## Compiler impérativement la variante PWM

ESP-IDF 5.4. Depuis le répertoire `../firmware` (par rapport à ce dossier), avec l'environnement ESP-IDF activé. Utiliser un dossier de compilation dédié, pour ne pas flasher le binaire DAC par erreur :

```sh
idf.py -B build-pwm -D NS_PERFORMANCE_PWM_CV=ON set-target esp32s3
idf.py -B build-pwm -D NS_PERFORMANCE_PWM_CV=ON build
idf.py -B build-pwm -D NS_PERFORMANCE_PWM_CV=ON -p COMx flash monitor
```

Sous Linux, remplacer COMx par le port UART-USB réel, ex. /dev/ttyUSB0. Au démarrage, attendre le log `CV backend: PWM 12-bit, 19 kHz; GPIO18/21/1/2`. Le firmware compilé normalement (option OFF) reste pour la PCB avec MCP4728 ; il n'active pas les GPIO PWM.

Pour programmer, retirer le DevKit de ses supports hors tension, débrancher le clavier et l'alimentation externe, utiliser le port USB-UART du DevKit seul. Déconnecter le PC avant de réinsérer le DevKit et d'alimenter le prototype. Ne pas combiner l'alimentation externe et les ports USB du DevKit.

## Ordre de réalisation

1. Poser les rails, l'entrée externe 5 V régulée 2 A et le PTC. Contrôler chaque rail hors tension et à vide. Ne **pas** connecter les rails Eurorack ±12 V.
2. Câbler le DevKit, l'USB-A femelle, son alimentation VBUS commutée TPS2051B, les résistances série D+/D− et la masse locale USB. Maintenir les fils USB très courts, rapprochés, éloignés de l'analogique et des PWM. Le port USB natif du DevKit reste libre. Le TPS2051B est spécifié pour 500 mA continus, pas un seuil de coupure précisément à 500 mA. Utiliser uniquement des appareils USB MIDI 1.0 compatibles et ne pas dépasser la consommation admise. Une protection ESD sur le breakout USB est recommandée.
3. Câbler le 74AHCT125, le DIN5, et CLOCK/RESET (0–5 V). MIDI OUT vers MIDI IN du CM1A ; régler le CM1A en mono/V-TRIG. Son CV1 pilote le pitch 1V/oct du VCO, TRIG1 pilote l'enveloppe. Le prototype n'a pas de sortie pitch.
4. Ajouter les filtres PWM et U3 (MCP6004). Mesurer sur chaque GPIO : 19 kHz nominal et duty correspondant à CC 0/64/127 ; sur les filtres, 0/1,66/3,3 V ; sur les jacks, 0/~2,5/~4,95 V. Mesurer aussi l'ondulation et les niveaux en charge 100 kΩ. Vérifier retour à zéro après STOP/PANIC et déconnexion USB. Écouter l'absence de sifflement ou de bruit de PWM une fois raccordé à une entrée de modulation. Si nécessaire, augmenter les C (au prix d'un temps de réponse plus long, nouvelle validation nécessaire).
5. Ajouter l'écran et les commandes. Les résistances I2C optionnelles ne sont à monter que si le module OLED ne fournit pas déjà les pull-ups nécessaires vers 3,3 V.
6. Retours des jacks à la masse commune. Les résistances 1k de sortie limitent le courant mais ne constituent pas une protection complète contre ±12 V ou les conflits entre deux sorties. Ne jamais connecter de telles tensions aux sorties ; pas d'entrées CV sur cette version.

## Vérification et régénération

```bash
python3 -m pip install reportlab
python3 generate_protoboard.py
python3 check_pwm_filter.py
cd ..
bash tests/run.sh
```

Le générateur suppose les polices DejaVu Sans de Linux dans `/usr/share/fonts/truetype/dejavu` (paquet fonts-dejavu-core sur Debian). Il vérifie la grille, l'absence de pastilles partagées, le mappage des GPIO et la continuité logique de chaque net. Le script de test vérifie les quatre réseaux RC contre le CSV et les GPIO du firmware, et calcule le modèle RC. Les CSV à séparateur point-virgule sont en UTF-8 BOM, lisibles dans LibreOffice Calc et Excel. L'implantation est une vue de positions et non un schéma de placement mécanique des modules externes ; les fils sont routés sur plusieurs niveaux d'isolation, pas en pistes cuivre.

Contrôles hôte C++ (moteur et backend LEDC avec API simulée), parité JS et cohérence de câblage réussis. Toolchain ESP-IDF absente : pas de compilation cible, pas de flash, d'essai USB ni de mesure matérielle effectués.

## Sources techniques

- [Espressif DevKitC-1 v1.1 : guide / GPIO](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html)
- [Espressif : dimensions et implantation DevKitC-1](https://dl.espressif.com/dl/schematics/PCB_ESP32-S3-DevKitC-1_V1.1_20220429.pdf)
- [Espressif LEDC ESP32-S3 (ESP-IDF 5.4)](https://docs.espressif.com/projects/esp-idf/en/v5.4/esp32s3/api-reference/peripherals/ledc.html)
- [TI TPS2051B : interrupteur USB](https://www.ti.com/product/TPS2051B)
- [TI SN74AHCT125](https://www.ti.com/lit/ds/symlink/sn54ahct125.pdf)
- [Microchip MCP6004](https://www.microchip.com/en-us/product/MCP6004)
- [MIDI Association : interface électrique DIN5](https://midi.org/5-pin-din-electrical-specs)
