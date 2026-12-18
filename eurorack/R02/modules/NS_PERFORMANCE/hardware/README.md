# Matériel NS_PERFORMANCE R01 — candidat
Deux projets KiCad 10.0.8 : `NS_PERFORMANCE_main.kicad_pro` et `NS_PERFORMANCE_front.kicad_pro`; chacun contient un schéma et une PCB non routée. Les symboles sont des blocs génériques **à broches numérotées explicites** (bibliothèque locale NSPerformance), pas des symboles analogiques détaillés. Le CSV donne toutes les connexions. Les deux connecteurs J3/J101 ont été contrôlés par les coordonnées des pads après retournement de la façade. Les 4 points de fixation internes concordent; vérifier hauteur/empilage mécanique avec les composants réels, largeur utile de rack, trous et fenêtre écran avant fabrication. DIN 5 broches à monter sur une découpe à définir : seul un petit faisceau 3 fils (J103 1→DIN 5, 2→DIN 4, 3→DIN 2) reste. Aucun PCB externe MIDI.

## Revue des blocs
- U3 ESP32-S3-WROOM-1-N8 (module nu, antenne PCB); alimentation 3,3 V dédiée; EN RC, boot 10k. UART de programmation 3,3 V externe sans alimentation. Le keepout d'antenne doit comprendre façade et métallisation : valider placement RF/mécanique, déplacer si nécessaire.
- U1/U2 DC-DC RECOM R-78B5.0-2.0 et R-78B3.3-2.0, rail +12 V protégé par fusible réarmable et Schottky; rail -12 V protégé séparément. 2 A est la capacité des convertisseurs, **pas** le courant que le rack peut délivrer. Le rail -12 V n'alimente que l'analogique. Vérifier découplage, tension d'entrée minimale, dissipation, marge du bus, polarité et puissance avant mise sous tension.
- USB-A host : TPS2051B, enable actif haut avec pulldown, OC actif bas avec pullup 3,3 V, limite nominale 500 mA. Protection ESD USBLC6-2SC6 près du port, résistances série D+/D− 22R près MCU. VBUS 5 V indépendante, aucune alimentation USB inverse du rack. Dimensionner la capacité VBUS conformément à la spécification USB (courant d'appel, 120 µF recommandé côté hôte), vérifier la chute de tension et le déclenchement de protection avec charge. Vérifier niveau logique EN/OC et caractéristiques/valeurs réelles.
- MCP4728 sur 3,3 V, référence VDD, LDAC bas. TL074 sous ±12 V, gain non inverseur 1+5,11k/10k ≈1,511, sortie pleine échelle nominale 4,99 V **à vide**; résistance série 1k pour sorties CV et impulsions. Du fait de cette résistance, la tension sous charge dépend de l'impédance du module receveur. Pas de garantie de calibration, offset ou précision V/oct. Vérifier stabilité en charge capacitive et protection contre patch accidentel sortie-sortie; revoir la protection si nécessaire.
- 74AHCT125 : tampon MIDI 5 V conforme au principe DIN 5 V (220 Ω vers +5 V sur pin 4, 220 Ω vers TX sur pin 5 ; blindage pin 2), clock/reset 0/+5 V. Pullup MIDI au repos, pulldown gate.
- SSD1306 I2C module 3,3 V : J104 GND, VCC, SCL, SDA; **vérifier le brochage exact de l'écran acheté**. Boutons actifs bas avec pullups internes. La fenêtre OLED et la découpe DIN ne sont pas réalisées. Façade PCB : jack TS verticaux QingPu PJ398SM et encodeur EC11. Vérifier empreintes avec les composants réellement approvisionnés.

## Routage (manuel)
4 couches conseillées : signaux, GND continu, alimentation, signaux. Paires USB D+/D− 90 Ω différentielles selon stack-up du fabricant ; tracés courts avec plans de masse continus, éviter les vias/stubs, vérifier le passage par le connecteur intercartes. Ne jamais utiliser un câble long pour D+/D−. Séparer retour numérique/USB et analogique autant que possible sans couper le plan de référence. Condensateurs près des broches. Alimentation dimensionnée pour courant réel et piste VBUS. Ajouter des points de test si nécessaire. Respecter les keepouts de l'antenne des deux cartes. Vérifier clearance MSOP et drill de footprint ESP32 contre les capacités du fabricant.

## Génération / contrôle
Linux KiCad 10 : `/usr/bin/python3 generate_design.py [chemin des empreintes KiCad]` régénère les sources **et écrase le placement manuel** ; ne pas relancer après avoir routé. Lancer `/usr/bin/python3 check_design.py` pour comparer toutes les connexions et le connecteur intercartes. Les ERC ne contrôlent pas les niveaux électriques car les symboles génériques utilisent des pins passives. Aucun DRC de fabrication accepté tant que toutes les liaisons restent en airwires.

## Sources techniques
- [CM1A Behringer](https://www.behringer.com/fr/products/0720-ABN)
- [ESP32-S3 USB Host ESP-IDF](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/usb_host.html)
- [TPS2051B datasheet](https://www.ti.com/lit/ds/symlink/tps2051b.pdf)
- [MCP4728 datasheet](https://ww1.microchip.com/downloads/en/devicedoc/22187e.pdf)
- [R-78B-2.0 series](https://recom-power.com/pdf/Innoline/R-78B-2.0.pdf)
- [MIDI DIN électrique](https://midi.org/5-pin-din-electrical-specs)
