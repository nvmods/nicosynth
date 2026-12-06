# Errata V4 → V4.1

Revue électronique du projet « synthé modulaire à patch physique ».
16 points, dont 5 bloquants. Le concept, le DSP et l'architecture Analyzer ne
sont pas remis en cause.

---

## Bloquants

### 1. Brochage ESP32-S3 invalide

`config.h` reprenait un mapping d'ESP32 classique.

| Signal | GPIO V4 | Problème |
|---|---|---|
| I2S DOUT / WS / BCLK | 22 / 25 / 26 | 22 et 25 **n'existent pas** sur l'S3 ; 26 est le CS de la flash SPI |
| ADC MOSI / SCLK / MISO | 35 / 36 / 37 | GPIO 33–37 sont pris par la **PSRAM octale** du N16R8 |
| SOFT3 / SOFT4 | 19 / 20 | USB-Serial-JTAG natif : flash et debug USB cassés |
| ADC_CS_EN | 46 | Strapping à pulldown interne ⇒ le 74HC154 démarrait **activé**, un /CS asserté au boot |
| MAX7219 LOAD | 3 | Strapping (sélection JTAG) |

**Corrigé** : brochage entièrement refait, onglet *Brochage ESP32-S3* de la BOM.

### 2. Budget GPIO impossible

34 GPIO demandés pour 25 broches non-strapping réellement libres.

**Corrigé** :
- les neuf `/CS` d'ADC et les neuf `PATCH_PD_EN` sortent de la chaîne 74HC595
  (nouveau module `shift_bus.cpp`) — le 74HC154 disparaît de la nomenclature ;
- les cinq soft keys et le poussoir d'encodeur passent sur un dixième 74HC165
  placé en tête de la chaîne d'entrées.

Résultat : **23 GPIO**, USB natif et console UART0 préservés, GPIO 41 et 42 en réserve.

### 3. Erreur ratiométrique sur la mesure d'ID

La V4 référençait le pont diviseur sur `+3V3_PATCH` (« rail logique filtré ») et
la conversion sur le LDO analogique local de chaque tranche. Deux LDO à ±2 %
donnent jusqu'à **±130 mV** d'écart, pour une fenêtre de décision de ±95 mV.
Le budget d'erreur était dépassé avant même de compter les résistances.

**Corrigé** : `+3V3_PATCH` devient la référence unique — résistances d'ID, `VREF`
**et** `VDD` des neuf MCP3208, haut de piste des soixante potentiomètres. Le
décodage se fait désormais sur le rapport V/VREF (`kNominalRatio` dans
`patch_matrix.cpp`) et non sur une tension absolue. La dérive du rail s'annule
intégralement.

Budget d'erreur résiduel avec des résistances 1 % : **±0,0017** en rapport, pour
une demi-fenêtre de 0,0267. Confortable.

### 4. Impédance de source dix fois trop élevée

Pour l'ID 1, 1,54 MΩ ∥ 100 kΩ ≈ **94 kΩ**. Sur un câble jack d'un mètre non
blindé, le couplage secteur se compte en dizaines de mV. Pire : un câble branché
d'un seul côté flottait sur 100 kΩ et pouvait franchir le seuil de l'ID 1, créant
un **patch fantôme**.

**Corrigé** : toute l'échelle divisée par dix (154 kΩ … 1 kΩ, pull-down 10 kΩ).
Les rapports — donc les tensions nominales — sont rigoureusement identiques.
Impédance maximale **9,4 kΩ**, consommation totale ~4,8 mA pour seize câbles.

### 5. Les câbles multiples étaient impossibles

La V4 notait « éviter plus de deux entrées en parallèle ». En réalité **deux
suffisaient** : deux pull-down de 100 kΩ en parallèle donnent 50 kΩ, et l'ID 16
passe de 3,00 V à 2,75 V, c'est-à-dire en plein dans la fenêtre de l'ID 15. Un
patch faux, sans aucune alarme.

**Corrigé** — c'est le changement le plus structurant :

- le pull-down quitte le jack pour la **sortie commune du 4067**, un seul par
  tranche (10 kΩ 0,1 %) ;
- il est **commuté** par un 2N7002 piloté par `PATCH_PD_EN`, lui-même issu de la
  chaîne 595 ;
- les entrées de patch sont **remappées sur les canaux MUX 12–15 de toutes les
  tranches** (elles étaient éparpillées sur les canaux 3 à 13 selon la tranche),
  ce qui rend la commutation possible sans perturber la lecture des potards ;
- le scan devient : commandes (canaux 0–11, pull-down ouvert), puis **un seul**
  canal de patch par passe, tranche par tranche, pull-down fermé.

À tout instant, un seul pull-down de 10 kΩ est actif dans la machine. Une source
peut donc alimenter autant de destinations qu'on veut : elles lisent toutes le
même rapport.

Coût : la voie de patch flotte vers `+3V3_PATCH` entre deux mesures et doit se
décharger à travers R_ID ∥ 10 kΩ (τ ≈ 95 µs au pire). D'où les **600 µs** de
stabilisation dans `scan_patch_slot()`, et un rafraîchissement complet du patch
en quatre passes (~35 Hz). Les commandes restent à ~150 Hz.

---

## Majeurs

### 6. Quantités fausses dans la nomenclature
`patch_destinations.csv` liste **32 destinations**, mais la BOM prévoyait 32 jacks
au total (« 16 sorties + 16 entrées ») et 16 pull-down, 16 résistances série,
16 condensateurs. → **48 jacks** et **32 réseaux d'entrée**.

### 7. Aucune limitation de courant pour les LED
Neuf 74HC595 pilotant jusqu'à 72 LED, sans une seule résistance série.
→ 48 résistances de 1 kΩ (74HC595 : 6 mA/sortie recommandés, 70 mA/boîtier).

### 8. 74HC165 sans tirage
Le composant n'a **aucune** résistance de tirage interne, et les entrées
inutilisées ne doivent jamais flotter. → 10 réseaux résistifs 8×10 kΩ.

### 9. Aucune protection sur 48 jacks exposés
Sur un panneau qui ressemble à de l'Eurorack, quelqu'un finira par y brancher un
vrai câble ±12 V. → résistance série portée de 1 kΩ à **2,2 kΩ** (défaut ±12 V
limité à ~4 mA) et **BAV199** (double diode faible fuite, ~5 nA : négligeable
devant 9,4 kΩ) vers `+3V3_PATCH` et `AGND`.

### 10. Alimentation sous-dimensionnée
Buck 2 A pour un Sunton 7" à ~0,8 A rétroéclairage compris, plus l'ESP32-S3 en
pointe, le MAX7219 et jusqu'à 48 LED. → **3 A**.

---

## Mineurs

11. **74AHCT125** : le 4e canal n'était pas traité. Entrée à GND, /OE au +5 V.
12. **RSET du MAX7219 à 10 kΩ** ≈ 40 mA crête par segment, soit quasiment le
    maximum du composant (minimum absolu 9,53 kΩ). → **28,0 kΩ**, ≈15 mA.
13. **PCM5102A** : XSMT, FMT, FLT, DEMP et SCK non définis. XSMT flottant = 
    soft-mute permanent, panne silencieuse classique. → tirage 10 kΩ sur XSMT,
    straps de configuration, SCK à la masse (PLL interne, pas de MCLK).
14. **BOM encore intitulée « V3 »**, ILI9341 marquée obligatoire alors que la V4
    supprime le TFT central. → ligne à 0, `tft_test.*` retiré du firmware.
15. **IDC 2x13 saturé** : ni AGND séparé, ni `PATCH_PD_EN`, ni amortissement
    d'horloge sur une nappe traversant neuf cartes. → **IDC 2x17 / nappe 34
    voies**, avec AGND, deux broches `+3V3_PATCH/VREF` et 33 Ω série sur
    `SPI_SCLK`, `IN165_CLK` et `LED595_SRCLK`.
16. **Trame MCP3208 codée en dur** sur le canal 0 sans traiter le bit D2 de
    l'octet de commande. → `read_adc(channel)` complète.

---

## Point laissé ouvert

**La masse.** Le courant d'identification part de `+3V3_PATCH` sur la tranche
source et revient à l'`AGND` de la tranche destination — **pas par la manche du
câble**, mais par le fond de panier. Tout décalage de masse entre tranches
s'ajoute directement à la tension mesurée.

La V4.1 sort `AGND` sur le connecteur, mais le routage reste à faire : il faut
une **barre de masse « patch »** commune à toutes les manches de jack, qui serve
aussi de retour au pull-down de mesure et de référence à `+3V3_PATCH`. À traiter
au moment du plan de masse du fond de panier, pas dans la nomenclature.

---

## Fichiers modifiés

| Fichier | Nature |
|---|---|
| `firmware/main/config.h` | réécrit — brochage S3 valide, cartographie MUX |
| `firmware/main/shift_bus.{h,cpp}` | **nouveau** — chaîne 595 : /CS, PD_EN, LED |
| `firmware/main/control_bus.cpp` | réécrit — scan découplé commandes/patch, trame MCP3208 |
| `firmware/main/digital_io.{h,cpp}` | réécrit — 10 registres 165, LED déléguées à shift_bus |
| `firmware/main/ui.cpp` | réécrit — encodeur en GPIO, poussoirs sur 165 |
| `firmware/main/patch_matrix.cpp` | décodage ratiométrique, remap canaux 12–15 |
| `firmware/main/app_main.cpp`, `CMakeLists.txt` | init de `shift_bus` en premier |
| `firmware/main/tft_test.{h,cpp}` | **supprimés** |
| `csv/source_ids.csv` | nouvelle échelle, colonnes rapport et Z source |
| `csv/patch_destinations.csv` | canaux 12–15 |
| `csv/connecteur_IDC_2x17_v4_1.csv` | **nouveau**, remplace le 2x13 |
| `csv/max7219_wiring.csv` | GPIO, 4e canal, RSET, DOUT |
| `bom/BOM_synthe_patch_physique_v4_1.xlsx` | 6 onglets |
