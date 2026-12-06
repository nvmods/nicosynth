# PATCHCORE V4.5-RC1 — consolidation de conception

**Statut : candidat prototype sur banc, NON LIBÉRÉ POUR FABRICATION.**

Base V4.4.3. Les 16 tranches, façades et 93 prises de routage, 8 CV réels, séquenceurs, Launchpad et jumeau numérique sont conservés. Les anciens schémas SSI2164, son firmware et le générateur d'origine sont archivés sous `legacy_v4_4_3_analogique_NON_FABRICABLE`. Les anciens documents de la V4.x sont historiques : le présent document et les exports RC1 font foi en cas de contradiction.

## Modifications intégrées

| Sous-ensemble | Modification effectuée | Validation encore requise |
|---|---|---|
| Backplane | ESP32-S3-WROOM-1 empreinte corrigée ; UART0 sur broches 36/37, BOOT/RESET ; pull-up /OE et /CS ; CVIO AUX5/6 ; UART looper ; /OC USB sur backplane | ouverture KiCad, ERC, encombrement antenne, brochage du module réel, signal integrity |
| Alimentation | Terre de référence commune GND, buck 5 V 5 A, buck logique 3,3 V 2 A, rail analogique local, distribution ±12 V externe | modules exacts, fusible/anti-inversion externe, appels de courant, chute des faisceaux, bruit, température |
| Tranches | ADC CH1..4 accessibles, 1 MΩ de rappel, CH5..7 à GND ; sélection ADC relâchée avant DAC | settling, diaphonie, MISO bus, débit |
| SPI | /CS CVIO inactifs à l'initialisation des 595, pull-up 10 kΩ, transactions courtes en buffers internes, une seule tâche active SPI2, plus d'accès audio SSI2164 | analyseur logique au démarrage et sous charge |
| CVIO | deux MCP4822 à 3,3 V gain x1 ; entrées avec sommation résistive, TLV9004 ; sorties avec OPA4197 et référence 1,25 V ; nouveaux schémas et conversion firmware | simulation, calibration, stabilité charge, protection connectique et hors tension |
| Looper | PCM1808 maître 24 bits / 64 BCK par trame, oscillateur externe, PIO RX/TX candidat sur GP16..19, mélange wet/dry, schéma complet de principe par faisceaux | compile Pico SDK + hardware_psram, oscillateur, mesures FIFO, DMA si nécessaire, audio, latence, SD |
| Face maître | A10K stéréo, liaisons AC, 100 Ω sortie ligne, référence commune ; ampli casque sous forme de module | référence exacte, impédance, niveaux, bruit, pas de charge casque sur DAC |
| Patch | 1 kΩ série sources en 1206 0,25 W ; 74HCS165 et clamps conservés ; interdiction branchements CV externes | seuils/tolérances, fan-out, injection rails, ESD, alimentations coupées |
| VCF | Le DSP reste actif quel que soit le commutateur Analog ; ancien filtre dangereux isolé, bypass physique par câble | nouveau véritable filtre et insertion DSP, à traiter en lot dédié |
| Générateur | génération autonome S-expression, références BOM et netlists CSV, placements sur grille, noms de sous-symboles corrects | ERC natif, audit des empreintes, transfert au PCB, DRC |

## CV I/O : calcul et câblage

Chaque entrée sommée via 100 kΩ depuis le jack, 60 kΩ vers VREF ADC 3,3 V et 150 kΩ vers GND : `V_ADC = 0,3 Vin + 0,5 VREF`. Points idéaux : −5 V → 0,15 V ; 0 V → 1,65 V ; +5 V → 3,15 V. Le TLV9004 bufferise chaque voie ; 100 Ω + 1 nF côté ADC. Les CV A..D utilisent les canaux ADC 1..4 directs et non le MUX. L'alimentation analogique du CVIO vient de la tranche APRÈS sa ferrite via le connecteur CH1..4 (ne pas relier en parallèle le rail de départ backplane). Les huit potentiomètres restent sur le MUX 0..7. Les paramètres `CvInRaw*` restent à leurs index logiques 8..11.

Le MCP4822 à 3,3 V est en gain x1 (bit GA=1) : 0,5 mV/code. Pour `Vout = 5 * Vdac - 4 * Vref` avec Vref=1,25 V, Rf 40 kΩ, Rg 10 kΩ, codes 0/2000/4000 donnent −5/0/+5 V. Résolution nominale 2,5 mV (3 cents par code à 1 V/octave). La résistance série 1 kΩ est comprise dans le retour DC de l'AOP ; 47 pF de compensation locale à valider avec câbles et charges. Ne pas brancher de matériel externe avant qualification : le DAC peut démarrer à 0 V et donc commander une sortie −5 V tant que le firmware n'a pas initialisé les voies. Il faudra un dispositif de mute/déconnexion matériel dans la version libérée. Les clamps BAT54S des entrées n'assurent pas seuls une protection hors tension ; la résistance de charge du rail réduit le risque en régime établi, pas hors tension.

## Looper : architecture réelle du prototype

PCM1808 : MD1=MD0=1, FMT=0, MCLK=12,288 MHz. 48 kHz, BCLK=3,072 MHz, 32 bits par slot (24 utiles). GP16=BCLK, GP17=LRCK, GP18=DOUT ADC, GP19=DIN DAC. Le RP2350 lit les deux canaux, convertit leurs 16 MSB en mono, transmet la boucle mono sur les deux canaux. Le PCM5102A wet est esclave avec PLL BCLK. Le cœur audio effectue le traitement et surveille les défauts FIFO ; ce pilote est **un candidat PIO sans DMA**, pas un pilote cible vérifié. Le DAC principal est connecté au LOOPER (dry L/R) puis la sortie mix au volume maître. Mixer analogique `0,5 dry + 0,5 wet`. Bypass si absent : câbler DAC principal directement à la face maître. Pas de sauvegarde SD réelle. 18 s × 4 pistes × 48000 × 2 = 6 912 000 octets = 6,59 Mio. L'horloge de synthèse principale et celle du looper sont distinctes : le lien analogique ne requiert pas de synchronisme d'échantillonnage, mais le verrouillage précis du tempo UART reste à mesurer.

## VCF : décision RC1 et plan de remplacement

Le filtre ancien avait une topologie de boucle et une commutation incohérentes, ainsi qu'une alimentation hors plage du CD4052. Il est donc impératif de ne pas l'assembler. RC1 conserve la synthèse numérique (pas de régression du routage VCF interne). Le bouton Analog est réservé, sans effet. Ce n'est pas la correction définitive du VCF. Une future insertion réellement intégrée devra avoir des canaux DAC d'envoi et ADC de retour séparés des sorties principales ; GPIO, horloges, latence de boucle, niveau, saturation, mode de filtre et protection devront être définis avant de recopier le circuit SSI2164 de référence. Une simple carte analogique en sortie ne reproduit pas le comportement de la matrice. L'option VCF réelle demeure une exigence ouverte, pas une fonction supprimée du projet.

## Sources de conception consultées

- Espressif ESP32-S3-WROOM-1 / Hardware Design Guidelines : https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf
- Microchip MCP4822 : https://www.microchip.com/en-us/product/MCP4822
- TI PCM1808, table 2 et 3, figure 24 : https://www.ti.com/lit/ds/symlink/pcm1808.pdf
- TI PCM5102A : https://www.ti.com/product/PCM5102A
- TI TLV9004 : https://www.ti.com/product/TLV9004
- TI OPA4197 : https://www.ti.com/product/OPA4197
- TI REF33 : https://www.ti.com/product/REF33
- TI TPS2051B : https://www.ti.com/product/TPS2051B
- Pimoroni PGA2350 : https://shop.pimoroni.com/en-us/products/pga2350
- SSI2164 : https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf (reprise future ; ancien schéma non libéré).
