# V4.1 → V4.2 — extension de l'échelle et modules manquants

La V4.1 corrigeait l'électronique. La V4.2 complète la **machine** : elle était
incapable de s'écouter au casque, n'avait pas de VCA à part entière, pas de
source aléatoire, pas d'utilitaires de CV, et surtout pas de face avant maître
alors que le fond de panier portait déjà un écran, un encodeur et cinq touches.

Cap posé : **machine 100 % autonome**. Pas de MIDI, pas d'entrée CV/Gate, pas de
clavier. Le séquenceur interne est le seul organe de jeu.

---

## 1. Échelle d'ID : 16 → 28 identifiants

Les 16 identifiants étaient tous attribués : impossible d'ajouter un module avec
une sortie de patch sans étendre l'échelle. Elle est passée à 24 pour les
modules manquants, puis à 28 quand le séquenceur est devenu un vrai séquenceur.

| | V4.1 | V4.2 |
|---|---|---|
| Identifiants | 16 | **28** |
| Pull-down de mesure | 10 kΩ | 10 kΩ (inchangé) |
| Plage de rapports | 0,0595 → 0,9091 | 0,0581 → 0,9050 |
| Écart minimal | 0,0533 | **0,0263** |
| Demi-fenêtre | 0,0267 | 0,0132 (≈ 43 mV) |
| Fenêtre retenue | 0,021 | **0,0099** (75 % de la demi-fenêtre) |
| Erreur résiduelle (1 %) | ±0,0017 | ±0,0017 |
| **Marge** | ×12 | **×5,8** |

Une marge de 5,8 reste correcte, d'autant que le rail s'annule (mesure
ratiométrique) et que l'impédance de source plafonne toujours à 9,4 kΩ. Les
valeurs sont en E96 1 %, de 162 kΩ à 1,05 kΩ.

**32 est le plafond** de cette approche résistive (marge ×5,3). Au-delà il
faudrait des résistances 0,1 % ou changer de principe de détection.

## 2. Modules ajoutés

| Tranche | Rôle | Sorties (ID) |
|---|---|---|
| **VCA** | Section VCA à part entière : gain, CV, offset, lin/expo | VCA (7) |
| **RANDOM** | S&H, aléatoire, slew — le grand absent du modulaire | S&H (19), Random (20), Slew (21) |
| **UTIL** | Deux atténuverseurs, offset, mélangeur de CV | Att A (22), Att B (23), CV Mix (24) |
| **SEQ A** | Séquenceur, pas 1 à 8 : un potentiomètre, un poussoir et une LED par pas | Seq CV (14), Seq Gate (15), Clock (28) |
| **SEQ B** | Séquenceur, pas 9 à 16, plus longueur, sens et glissando | CV 2 (25), Gate 2 (26), Accent (27) |
| **MASTER** | Écran, afficheur, transport, volume, casque, sortie ligne, interrupteur | aucune |

Deux sorties ont aussi été ajoutées à des tranches existantes : **Sub** sur
VCO 1 (ID 17) et **Mix** sur MIX (ID 18).

**ROUTING a disparu** : ses trois potentiomètres de dosage faisaient double
emploi avec les atténuverseurs de UTIL, et sa sortie « VCA » n'avait rien à faire
dans une matrice de routage. Le VCA devient une vraie tranche.

## 2bis. Le séquenceur devient un vrai séquenceur

En V4.1 la tranche SEQ n'avait que Tempo, Swing et Gate Length : une horloge, pas
un séquenceur. Il fallait un organe par pas.

Une carte tranche offre 12 commandes analogiques, 8 entrées numériques et 8
sorties LED. **Un rang de 8 pas la remplit exactement** :

- 8 potentiomètres de pas + 3 potentiomètres de fonction = 11 commandes sur 12 ;
- 8 poussoirs de pas = les 8 entrées du 74HC165, il n'en reste aucune.

D'où **deux tranches** : SEQ A pour les pas 1 à 8, SEQ B pour les pas 9 à 16.

Deux conséquences en cascade :

1. **Le transport a déménagé sur la face maître.** Run, Stop, Rec, Page, Shift et
   deux touches libres occupent les bits 1 à 7 du registre 74HC165 « UI » du fond
   de panier — le bit 0 étant le poussoir de l'encodeur. Ces bits étaient
   disponibles, et c'est de toute façon là que le transport a sa place.
2. **Les 16 LED de pas passent par le MAX7219**, sur les lignes DIG4 et DIG5. Les
   74HC595 des tranches SEQ ne pouvaient pas les prendre en charge de manière
   cohérente, et le MAX7219 n'utilisait que 4 de ses 8 digits. DIG6 et DIG7
   restent libres : 16 LED de plus si besoin.

Le second rang apporte aussi une **deuxième piste CV/Gate** et une sortie
**Accent**, plus une sortie **Clock** qui permet de patcher l'horloge du
séquenceur vers l'entrée Clock du LFO ou le Trig de RANDOM sans consommer la
sortie Gate.

## 3. Chemin audio de sortie

C'était le manque le plus embarrassant : en V4.1 la seule écoute possible passait
par un connecteur nu sur le fond de panier.

- **Volume : potentiomètre stéréo passif** dans le chemin audio, pas un
  potentiomètre lu par l'ADC. Atténuation analogique, aucune perte de résolution
  numérique, et cohérent avec l'esprit de la machine.
- **Ampli casque** (TPA6132 ou PAM8908) + jack 6,35 stéréo.
- **Sorties ligne L/R** en 6,35, prises après le volume.
- **Interrupteur général** et LED de mise sous tension.

## 4. Conséquences matérielles

| Ressource | V4.1 | V4.2 | Plafond |
|---|---|---|---|
| Tranches | 9 | **12** | 16 (2× 74HC595 de /CS) |
| Sources de patch | 16 | **28** | 32 (échelle résistive) |
| Destinations | 32 | **42** | 48 (4 canaux MUX/tranche) |
| Commandes analogiques | 55 | **82** (dont 16 pas) | 144 |
| Interrupteurs | 30 | **49** | 96 |
| Jacks 3,5 mm | 48 | **70** | — |
| LED de tranche | 48 | **70** | 96 |
| LED de pas (MAX7219) | 0 | **16** | 32 (DIG4..DIG7) |
| Poussoirs de transport | 3 | **7** | 7 (bits 1-7 du 165 « UI ») |
| GPIO ESP32-S3 | 23 | **23** | 25 |

**Le brochage ne bouge pas.** Les trois tranches supplémentaires passent par les
/CS et PATCH_PD_EN déjà disponibles sur la chaîne 595 — c'est exactement ce que
cette architecture avait été conçue pour absorber. Le registre « UI » et les
digits inutilisés du MAX7219 ont absorbé le reste.

**L'alimentation, si** : le buck passe de 3 A à **5 A** (12 tranches, 70 LED,
l'écran Sunton et l'ampli casque).

## 5. Format mécanique

Sur une seule rangée, treize faces avant font 1,55 m. La machine est donc
présentée sur **deux rangées** : environ **784 × 356 mm**, hauteur de panneau
175 mm. Rangée du haut : VCO 1, VCO 2, VCF, ENV, LFO, MIX, VCA. Rangée du bas :
SEQ A, SEQ B, FX, RANDOM, UTIL, MASTER.

Les faces avant sont vérifiées géométriquement : aucun perçage ne sort du
panneau, et aucune paire de perçages n'est à moins de 1 mm bord à bord.

---

## Ce qui reste ouvert

1. **Le plan de masse**, toujours. `AGND` et `DGND` ne se rejoignent qu'en un
   point ; toutes les manches de jack rejoignent la barre `PATCH_GND`. Ça ne se
   vérifie qu'au routage.
2. **Le DSP.** Les tranches VCA, RANDOM, UTIL, SEQ A et SEQ B existent côté
   matériel, façade et matrice de patch, mais leurs modèles audio ne sont pas
   écrits. Les paramètres sont déclarés (`VcaGain`, `RndRate`, `UtilAttenA`,
   `SeqStep1`…`SeqStep16`), les destinations sont routables, le moteur ne les
   consomme pas encore. Le séquenceur 16 pas deux pistes est le plus gros
   morceau restant.
3. **Le brochage de trois composants** reste à vérifier sur la fiche du fabricant
   retenu : afficheur 7 segments, module PCM5102A, module ampli casque.

## Régénération

Tout descend de `generateurs/machine.py`, qui décrit les 12 tranches, les 28
identifiants et les 83 paramètres. Modifier une tranche là-bas, puis :

```bash
pip install kiutils openpyxl cairosvg
cd generateurs
python3 machine.py        # vérifie la cohérence (plafonds, écarts d'ID)
python3 gen_firmware.py   # config.h, parameters.h, patch_types, patch_matrix, control_bus
python3 gen_docs.py       # les 4 CSV et la nomenclature
python3 boards.py         # les 5 schémas KiCad
python3 panels.py         # les 12 faces avant
```

`machine.py` refuse de générer si une tranche dépasse 4 entrées de patch,
8 interrupteurs ou 12 commandes, ou si l'écart minimal de l'échelle d'ID passe
sous 0,025. Les faces avant s'élargissent automatiquement jusqu'à ce que tout
tienne dans les 175 mm de haut.
