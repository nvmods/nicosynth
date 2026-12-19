# NicoSynth Performance R01 — montage protoboard

Version économique de NS_PERFORMANCE, sans PCB personnalisé, avec le CM1A acheté séparément. N'altère ni les fichiers PCB d'origine ni le firmware : les GPIO de Performance R01 sont conservés. Le plan PDF, les CSV et le générateur Python constituent une proposition de prototype à câbler et à éprouver, **pas** une carte certifiée ni testée sur matériel.

## Implantation

Utiliser une plaque à pastilles indépendantes (ni breadboard ni bandes de cuivre) de 100 × 160 mm, pas de 2,54 mm, avec au moins 36 × 56 pastilles utiles. Le PDF donne une implantation recto à l'échelle 1:1, quatre vues miroir côté soudures, une nomenclature et des listes de fils à cocher. Choisir le coin supérieur du plan et reporter les coordonnées avant de retourner la plaque. Contrôler le trait étalon de 25,4 mm à l'impression (100 %, pas « ajuster »). Utiliser exclusivement des fils isolés pour les liaisons point à point et des fils étamés pour les quatre rails indiqués. Pas de connexion aux croisements.

Le DevKit retenu est précisément l'ESP32-S3-DevKitC-1 44 broches officiel, avec deux rangées au pas de 2,54 mm et un entraxe de 22,86 mm entre elles. Vérifier l'exemplaire réel avant de souder les supports. Les breakouts, l'OLED, les jacks et les boutons sont déportés et câblés par étiquette, car leurs empreintes physiques varient. Le TPS2051B SOIC-8 se monte sur un adaptateur DIP300 mil, les deux autres CI sur supports DIP14.

## Ordre de réalisation

1. Poser les rails, l'entrée externe 5 V régulée 2 A et le PTC. Contrôler chaque rail hors tension et à vide. Ne **pas** connecter les rails Eurorack ±12 V.
2. Câbler le DevKit, l'USB-A femelle, son alimentation VBUS commutée TPS2051B, les résistances série D+/D− et la masse locale USB. Maintenir les fils USB très courts, rapprochés, éloignés de l'analogique. Le port USB natif du DevKit reste libre. Le TPS2051B est spécifié pour 500 mA continus, pas un seuil de coupure précisément à 500 mA. Utiliser uniquement des appareils USB MIDI 1.0 compatibles et ne pas dépasser la consommation admise. Une protection ESD sur le breakout USB est recommandée.
3. Câbler le 74AHCT125, le DIN5, et CLOCK/RESET (0–5 V). MIDI OUT vers MIDI IN du CM1A ; régler le CM1A en mono/V-TRIG. Son CV1 pilote le pitch 1V/oct du VCO, TRIG1 pilote l'enveloppe. Le prototype n'a pas de sortie pitch.
4. Ajouter le MCP4728 (I2C sur GPIO4/5, VCC 3,3 V, LDAC à GND ; adresse 0x60 attendue, 0x64 selon module) et le MCP6004 alimenté en 5 V. Quatre sorties unipolaires nominales 0–4,95 V à vide, non calibrées pour le pitch ; tension maximale en charge un peu plus faible. Retours de jack à la masse commune. Les résistances 1k de sortie limitent le courant mais ne constituent pas une protection complète contre ±12 V ou les conflits entre deux sorties. Ne jamais connecter de telles tensions aux sorties ; pas d'entrées CV sur cette version.
5. Ajouter l'écran et les commandes. Les résistances I2C optionnelles ne sont à monter que si les modules ne fournissent pas déjà les pull-ups nécessaires vers 3,3 V. Avec les périphériques optionnels absents, la phase USB/MIDI doit être validée sur banc avec le firmware réel (des sondes I2C peuvent retarder la boucle).
6. Pour flasher, retirer le DevKit de ses supports hors tension, débrancher le clavier, utiliser seul le port USB-UART du DevKit. Déconnecter le PC avant de réinsérer le DevKit et d'alimenter le prototype. Ne pas combiner l'alimentation externe et les ports USB du DevKit.

## Vérification et régénération

```bash
python3 -m pip install reportlab
python3 generate_protoboard.py
```

Le générateur suppose les polices DejaVu Sans de Linux dans `/usr/share/fonts/truetype/dejavu` (paquet fonts-dejavu-core sur Debian). Il vérifie la grille, l'absence de pastilles partagées, le mappage des GPIO et la continuité logique de chaque net. Les CSV à séparateur point-virgule sont en UTF-8 BOM, lisibles dans LibreOffice Calc et Excel. L'implantation est une vue de positions et non un schéma de placement mécanique des modules externes ; les fils sont routés sur plusieurs niveaux d'isolation, pas en pistes cuivre.

## Sources techniques

- [Espressif DevKitC-1 v1.1 : guide / GPIO](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html)
- [Espressif : dimensions et implantation DevKitC-1](https://dl.espressif.com/dl/schematics/PCB_ESP32-S3-DevKitC-1_V1.1_20220429.pdf)
- [TI TPS2051B : interrupteur USB](https://www.ti.com/product/TPS2051B)
- [TI SN74AHCT125](https://www.ti.com/lit/ds/symlink/sn54ahct125.pdf)
- [Microchip MCP6004](https://www.microchip.com/en-us/product/MCP6004)
- [Microchip MCP4728](https://ww1.microchip.com/downloads/en/devicedoc/22187e.pdf)
- [Adafruit MCP4728 : exemple de breakout et brochage](https://learn.adafruit.com/adafruit-mcp4728-i2c-quad-dac/pinouts)
- [MIDI Association : interface électrique DIN5](https://midi.org/5-pin-din-electrical-specs)
