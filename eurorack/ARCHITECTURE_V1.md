# NicoSynth Eurorack — architecture V1 / RFC
Date : 2026-12-07. Statut : conception candidate, NON FABRICABLE. Aucun remplacement de la RC4.2 ni de refonte_rc5/tranche dans cette PR.

## Décision
Remplacer les jacks ID et la matrice numérique obligatoire par des jacks TS 3,5 mm transportant réellement une tension référencée à GND. Un module doit fonctionner seul dans un rack tiers, sans firmware maître, et un module tiers doit fonctionner dans notre rack. Le bus ne fournit que l'alimentation par défaut. Pas de connexion directe GPIO/ADC/DAC aux jacks. Pas de communication propriétaire nécessaire au son. L'audio numérique reste autorisé à l'intérieur d'un module; VCF/VCA/mixage analogiques en priorité. Patches manuels; pas de rappel physique automatique. Pas de normalisation inter-modules cachée.

## Référentiel
Doepfer A-100 : https://www.doepfer.de/a100_man/a100t_e.htm
HAGIWO catalogue : https://note.com/solder_state/n/n54e016f19c94?hl=en
MOD1 : https://github.com/modulove/MOD1 ; https://note.com/solder_state/n/nc05d8e8fd311?hl=en
EuroPi : https://github.com/Allen-Synthesis/EuroPi
Moritz Klein / Erica EDU : https://www.ericasynths.lv/news/post/mki-x-esedu/
Erica DIY historique : https://github.com/erica-synths/diy-eurorack
HAGIWO #36 dual LM13700 VCA, #26 V2044 VCF, #46 dual EG, #12 sync LFO, #11 MIDI-CV, #30 euclidean, #7 quantizer, #27 mixer, #18/#19 oscillator sont des pistes à auditer et non des schémas déjà adoptés. Vérifier licences par projet/fichier (matériel, logiciel, documentation et attribution) avant réutilisation; aucun code/schéma tiers copié ici. Les prix de composants publiés historiquement n'incluent pas forcément PCB/face/alimentation/transport.

## Contrat électrique candidat
- Alimentation ±12 V; bus 16 broches compatible A-100, module IDC 10 broches (1-2 -12V, 3-8 GND, 9-10 +12V); repère -12V, câble vérifié aux deux extrémités, protection inversion sur les deux rails; ne pas présumer compatibilité mécanique de tous les détrompeurs. Régulation locale +5/+3.3V; pas de dépendance au +5V bus, CV/Gate bus NC. Mise hors tension pour installer. Alim externe certifiée basse tension, bus protégé, courant mesuré par rail, marge de 30% sur consommation mesurée.
- Audio nominal ±5V (10 Vpp); LFO ±5V ou 0..5V selon mode; EG 0..8V; pitch 1V/octave plage source 0..8V, récepteur cible 0..8V, hors plage saturation sûre; 0V = C2 pour MIDI-CV Nico par convention réglable et non norme générale. Gate sortie 0/5V, entrée seuils bas <=1V / haut >=3V, hystérésis, accepte +12V. Autres CV entrée plage utile selon module, notamment modulation ±5V et EG 0..8V pour VCA. Entrées patch candidates tolérance ±12V continue, y compris MCU hors tension, à valider; plage tolérée distincte de plage utile. Ne jamais relier deux sorties ensemble; une sortie sur plusieurs entrées via mult, buffer de précision pour pitch. 
- Entrées audio/CV nominales 100k sauf justification; CV DC-coupled. Buffer, atténuation/offset et limitation adaptés à chaque ADC, clamp sans injection excessive, protection ESD. Sorties bufferisées, résistance série/limitation court-circuit à tester; pour pitch compenser la chute sous charge, tester à 100k et plusieurs charges. Repos démarrage: gate bas, sorties audio muettes jusqu'à init stable.
- Audio numérique: codec/DAC audio I2S et conditionnement analogique + reconstruction/anti-alias adaptés; pas de PWM brut sur jack. CV lente: DAC SPI externe (12 bits possible pour LFO/EG, 16 bits préférés pitch) avec référence stable, calibration gain/offset, plage et résolution réellement mesurées. Arduino Nano/ATmega328P pour clocks/gates et CV lentes, RP2040/Pico pour DSP léger, RP2350 pour looper, ESP32-S3 USB host MIDI si nécessaire. Pour pitch, cible erreur <=5 cents sur cinq octaves, 1 cent = 0,833mV, tester température/charge. Audio-rate FM analogique ou ADC/DSP audio approprié; aucune promesse FM audio-rate sur ADC de contrôle.
- Jacks TS 3.5mm tip signal sleeve GND. 3U, 128.5mm hauteur face nominale, pas 5.08mm/HP; largeur réelle et trous à ajuster aux rails/jeu, validation mécanique sur les jacks/pots choisis. PCB face FR4 optionnel, deux couches par défaut, quatre si intégrité signal/plan de masse justifié. Profondeur cible <=45mm hors câble, à vérifier. Pas de panélisation avant validation individuelle.

## Rack de départ 84 HP
Voir modules.json pour interfaces candidates et patch explicite. Ordre MIDI/CV, VCO1, VCO2, MIX, VCF, dual VCA, EG, LFO, UTIL, OUT; 68HP occupés, 16HP libres. Un VCO suffit au premier son; duplication sans révision PCB. Ajouter plus tard SEQ, percussion, quantizer, looper et analyseur selon usage. Les HP sont des budgets mécaniques, pas des dimensions approuvées.
- NS-MIDI: USB host (vérifier classe USB, VBUS 5V limité en courant et budget), DIN MIDI isolé optionnel, mono last-note, pitch/gate/vel/mod/clock/reset. Le clavier USB seul ne communique pas avec un port USB device ordinaire.
- NS-VCO: RP2040 + ADC pitch précis et DAC audio externe; sine/tri/saw/pulse, FM attenuée, sync et PWM CV en extension; comparer avec VCO analogique AS3340 séparé si souhaité. Bande limitée et aliasing à mesurer. 
- NS-MIX: sommateur AOP DC 3 voies, gains/atténuateurs, headroom. 
- NS-VCF: analogique candidat V2044/AS3320 ou SSI2164 à vérifier par datasheet et banc; privilégier LP résonant simple au prototype, pas annoncer multimode si sorties non conçues. 
- NS-VCA: LM13700 double linéaire DC avec conversion CV et contrôle d'offset/distorsion, comparaison option SSI2164. 
- NS-EG: dual ADSR, gate, sortie 0..8V, DAC CV. 
- NS-LFO: Pico/Nano, rate, shape, clock sync, sortie bipolaire et gate carré; filtrage et réponse calibrés.
- NS-UTIL: mult bufferisé pitch + atténuverteur/offset indépendant; prévoir gain unitaire précis. 
- NS-OUT: entrée audio rack, atténuation vers ligne, ampli casque dédié (ne jamais brancher directement un casque aux sorties rack).
- Extensions: séquenceur/clock et trigger euclidien HAGIWO, drums, looper RP2350, scope, effets. Prévoir entrées/sorties réelles et commandes locales; USB/MIDI et affichage facultatifs. 

## Migration RC4
Les sources historiques restent intactes: kicad/tranche, panel_*, backplane, distribution, face_maitre, banc ID et firmware patch_layout_rc4 ne sont pas la base de routage nouvelle. La carte CVIO démontre une adaptation réelle ±5V mais son multiplexage est control-rate et ses jacks ID ne doivent pas être conservés. Réutiliser uniquement blocs vérifiés: algorithmes DSP VCO/LFO/EG, pile notes MIDI (jumeau_numerique/midi-core.js), logique séquenceur et looper. Extraire composants DSP en modules indépendants, tester hôte vs cible; ne pas transposer les drivers/RTOS sans audit. Le looper RP2350 PCM1808/PCM5102A reste candidat (DMA audio à compléter/qualifier, commande UART à remplacer par commandes locales et CV/gate). Analyseur Sunton: nouvelle entrée audio protégée, autonome. SSI2164 séparé: ne pas prétendre qu'il est déjà raccordé au DSP. Ancien panneau RC4 à ne pas commander pour ce pivot.

## Jumeau numérique V1
Conserver RC4 jouable tel quel. Nouveau mode/rack indépendant lisant modules.json, ports physiques directionnels avec amplitudes en volts, pas d'identifiants de matrice ni de restriction artificielle audio/CV (limites de bande du module simulées). Graphe de câbles explicite, un driver par entrée, fan-out autorisé; feedback traité avec délai/solveur explicite, pas de cycle instantané non défini. Modéliser saturations, gain, offset, quantification et fréquence d'échantillonnage; distinguer simulation nominale et résultats mesurés. MIDI produit pitch/gate/vel/mod/clock au lieu de piloter implicitement les VCO. Rack initial non patché; preset « première voix » dans modules.json. Import RC4 non automatique. Aucune affirmation de fidélité physique avant mesure.
 
## Qualification et ordre de réalisation
1. Schéma commun protection/power/ADC/DAC + banc alimentation/mesure; vérifier pinout, datasheets, BOM, empreintes réelles, ERC.
2. VCO, MIDI-CV, EG, VCA, OUT: patch minimal audible; ajouter MIX, VCF, LFO, UTIL. Chaque module testé seul avec source externe. 
3. Mesurer ±12V entrée (alimenté/non alimenté), court-circuit sortie à masse, erreur pitch 5 octaves et plusieurs charges, seuils gates, courant repos/charge, bruit audio/THD/réponse, amplitude modulation et enveloppe, comportement reset, diaphonie numérique. Utiliser alimentation de labo limitée courant et injecteur protégé; ne pas faire de hot-plug alimentation. Valider branchement rack tiers dans les deux sens.
4. ERC/DRC natifs KiCad sans violations non justifiées, zone de masse remplie, revue schéma par carte, test mécanique et 3D, prototypes assemblés et mesures enregistrées; aucun Gerber libéré avant revue. 
5. Adapter jumeau aux mesures, tests de contrats (ports et presets), simulation vs traces firmware par module. Panéliser seulement après validation, regrouper 2 et 4 couches séparément; vérifier attaches et règles fabricant.
 
## Livrables de cette RFC
Architecture et manifestes de ports/patchs uniquement. Aucun schéma KiCad nouveau, aucune BOM de commande, firmware ou jumeau exécutable modifié; aucune qualification électrique réalisée. Cibles et choix de composants candidats, non approuvés.
