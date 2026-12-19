# NS_PERFORMANCE R01 — assistant de jeu NicoSynth
**CANDIDAT DE PROTOTYPE — NON LIBÉRÉ POUR FABRICATION.** Aucune modification du panneau P00/R03 ni du MIDI/CV commercial.

## Architecture
Un ESP32-S3 reçoit un clavier USB MIDI 1.0 ou un Launchpad Legacy (un périphérique à la fois, câble 0). Le processeur envoie les notes à un **Behringer CM1A** par MIDI DIN 5 broches, 31 250 bauds. Configurer le CM1A en mono, mode V-TRIG +5 V et plage 1 V/oct compatible avec le VCO (commencer par System 100/2500, vérifier le zéro et les limites). Le CM1A ne participe pas aux quatre modulations. Aucun PCB Electric Druid.

| Sortie | Fonction |
|---|---|
| MIDI OUT | Note On/Off, pitch bend, clock MIDI 24 PPQN, Start/Stop ; canal de sortie 1 par défaut |
| CV1 | CC1 (modulation) |
| CV2 | CC74 (cutoff) |
| CV3 | CC71 (résonance) |
| CV4 | CC11 (expression) |
| CLOCK | Impulsion 5 ms, une fois par pas (double-croche), swing appliqué |
| RESET | Impulsion 5 ms au début d'un motif |
Les CV sont unipolaires 0–5 V nominales, 12 bits. Leurs affectations sont fixes en R01. Pas de sortie de pitch, pas de CV bipolaire ou de calibration de pitch. Les sorties CLOCK/RESET sont tamponnées à 5 V; pas de synchro externe entrante en R01.

## Essayer d'abord sans PCB
Dans [le jumeau RC4.2](../../../../jumeau_numerique/README.md), ouvrir la section NicoSynth Performance. Charger un preset basse électro vintage, sélectionner Riff, Accord arpégé ou Séquence. Jouer une touche sur le clavier ou utiliser JOUER DO, puis STOP. Les notes/silences du moteur sont les mêmes qu'en C++ (test de parité). En mode Direct, le fonctionnement RC4 reste d'origine.
- Direct, Gamme (note corrigée), Arpège (notes tenues + octaves), Accord arpégé (triade diatonique), Riff (motif fixe original), Séquence (16 intervalles éditables et silences), Random (motif déterministe).
- Tempo 30–300 BPM, gate 5–95%, swing 0–50%, octaves 1–3, gammes chromatique/majeure/mineure naturelle/pentatonique mineure, tonalité, ordre montant/descendant/aller-retour.
- HOLD permet de garder le motif après relâchement. Tout changement de configuration arrête le motif (sauf HOLD physique). STOP/PANIC et déconnexion coupent les notes. Le modèle RC4 reste monophonique pour le jeu Performance : « Accord » signifie accord **arpégé**, pas polyphonie simultanée.
- Presets browser = localStorage (4 slots + export/import JSON). Firmware = NVS (4 slots). Les formats ne sont pas interchangeables automatiquement.
- Les quatre CV numériques sont affichées dans le navigateur, sans ajout de source au patch RC4. Le module physique les fournit sur jacks. Le preset timbre du jumeau est indépendant du preset Performance.

## Variante économique sur protoboard (R02-PB PWM)

Pour une construction à la main **sans MCP4728**, voir [le dossier protoboard R02-PB PWM](protoboard/README.md) et [le guide de câblage](protoboard/NicoSynth_Performance_Protoboard_R02_PWM.pdf). Quatre CV PWM filtrés (GPIO18/21/1/2), même affectation des CC et même moteur. Le CM1A reste responsable du pitch/gate. Compiler avec `-B build-pwm -D NS_PERFORMANCE_PWM_CV=ON` ; le firmware DAC d'origine reste le choix par défaut pour la PCB. Ne pas mélanger le câblage R01 et R02.

## Firmware autonome
Cible ESP-IDF **5.4**, ESP32-S3, USB natif GPIO19/20, UART1 DIN, I2C pour MCP4728 adresse 0x60 + OLED SSD1306 128x64 adresse 0x3c.
```sh
cd firmware
idf.py set-target esp32s3
idf.py build
idf.py -p COMx flash monitor
```
Utiliser UART0 3,3 V (GPIO43/44, EN/BOOT) et jamais le port host USB pour programmer. Voir `firmware/main/pins.hpp`. Pas d'ESP-IDF installé dans le banc de développement de cette livraison : le firmware cible **reste à compiler/flasher**. Le cœur C++ a été compilé/testé sur hôte g++.

Façade : MODE (cycle), HOLD (bascule), PLAY (Do/tonique jusqu'à STOP), STOP (panic). Encodeur : rotation modifie le réglage choisi ; clic court passe au suivant ; 0,7–1,8 s rappelle le preset sélectionné ; ≥1,8 s sauvegarde. Sélecteur SURFACE : 0 = notes MIDI standards, 1 = Launchpad Legacy. CANAL règle le canal MIDI de sortie (entrée omni), pas le filtre d'entrée. Écran non rafraîchi pendant les séquences chronométrées pour limiter le jitter I2C.

### Launchpad Legacy (mapping candidat, non testé sur périphérique)
Adresses notes = ligne × 16 + colonne, indices 0..7, orientation selon le modèle.
| Ligne | Action |
|--|--|
| 0–1 | 16 pas de séquence : silence / intervalle 0 |
| 2–3 | notes 48–63 pour jouer/transposer |
| 4 | 7 modes |
| 5 | 4 presets à rappeler |
| 6 | col. 0 HOLD, 1 STOP, 2 PLAY |
| 7 | réservée |
Le mapping ne présume pas un Launchpad X/MK3. **Pas encore de retour LED** : endpoint OUT optionnel, protocole dépendant du modèle. La prise USB Host ne prend pas en charge les hubs en R01; ne pas relier deux périphériques directement à ce connecteur.

## Matériel
Sources KiCad 10.0.8 dans [hardware](hardware/README.md). Carte principale 74 × 112 mm, façade 80,8 × 128,5 mm (16 HP, largeur à valider), connecteur 32 broches aligné à l'arrière. Implantation indicative, PCB **non routés**, ne pas générer les Gerbers en production.
Consommation du contrôleur USB à mesurer et confirmer < 500 mA; le budget du rail +12 V du rack doit inclure tous les modules.

## Tests reproductibles
```sh
bash tests/run.sh
# Linux avec KiCad + pcbnew :
/usr/bin/python3 hardware/check_design.py
```
Voir [VALIDATION.md](VALIDATION.md). Pas de fabrication avant compilation, essais USB, mesures analogiques, routage complet, revue électrique et DRC conformes.
