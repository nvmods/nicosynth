# Surface Launchpad Mini MK1/MK2 — V4.3.2

## Périmètre

Cette évolution transforme un **Novation Launchpad Mini Legacy (MK1 ou MK2)** en surface de contrôle du synthé. Elle ne constitue pas encore une entrée MIDI musicale générique : un clavier USB-MIDI, DIN ou TRS sera traité dans une évolution séparée.

Le client USB filtre volontairement les périphériques :

1. fabricant USB Novation (`VID 0x1235`) ;
2. nom produit contenant `Launchpad`, ou PID Legacy connu `0x0036/0x0037` si le descripteur de chaîne est absent ;
3. interface USB Audio / MIDIStreaming avec endpoints Bulk **ou Interrupt** IN et OUT.

Un clavier Novation ou un autre périphérique USB-MIDI ne sera donc pas interprété comme une grille de pads.

## Architecture

```text
Launchpad Mini MK1/MK2
        │ USB-MIDI Legacy
        ▼
carte USB-A HOST derrière la face maître
        │ D- / D+
        ▼
GPIO19 / GPIO20 — PHY USB-OTG ESP32-S3
        │
        ├── usb_midi_host.cpp     énumération et transferts USB-MIDI
        ├── launchpad_legacy.cpp  coordonnées, couleurs et paquets Legacy
        ├── launchpad_surface.cpp pages et retour LED
        └── performance_control   état de performance partagé avec le DSP
```

Les callbacks USB déposent les messages dans la logique de surface. Ils ne modifient jamais directement le traitement d'un bloc audio.

## Répartition matérielle

L'intégration est divisée en deux cartes pour respecter l'implantation USB :

- **fond de panier** : GPIO19/20, résistances série 22 Ω et connecteur de liaison ;
- **petite carte USB de face maître** : USB-A, TPS2051B, USBLC6-2SC6, réservoir VBUS et connecteur UART0.

D-/D+ doivent être transportés entre les deux cartes comme une paire courte et appairée, idéalement avec un morceau de câble USB interne ou une liaison PCB à impédance contrôlée. Une nappe IDC ordinaire et longue n'est pas recommandée.

Le générateur `generateurs/boards.py` sait produire un septième schéma `usb_launchpad/usb_launchpad.kicad_sch`. Le fichier `.kicad_sch` doit encore être généré localement avec `kiutils==1.4.8`.

## Circuit USB Host à ajouter

### Données

| Net | Connexion |
|---|---|
| `USB_D-` | GPIO19 → 22 Ω sur fond de panier → paire interne → USBLC6 → USB-A D- |
| `USB_D+` | GPIO20 → 22 Ω sur fond de panier → paire interne → USBLC6 → USB-A D+ |
| Protection | USBLC6-2SC6 au plus près du connecteur |
| Blindage | empreinte permettant 0 Ω ou réseau 1 MΩ // 1 nF vers châssis/GND |

Les deux pistes doivent être courtes, parallèles, appairées et sans dérivation. Les résistances série sont placées près de l'ESP32-S3, la protection ESD près du connecteur.

### VBUS

```text
+5V principal ── TPS2051B ── +5V_USB ── USB-A VBUS
                    ▲   │
              EN ◄──┘   └── /OC ── 10 kΩ pull-up ── bit libre 49 du 74HCS165 de patch
               │
        AUX3 du 74HC595
```

Composants retenus :

- interrupteur high-side USB **TPS2051B** ;
- 120 µF + 100 nF sur `+5V_USB`, proches du connecteur ;
- pull-down 100 kΩ sur `EN`, afin que VBUS reste coupé au démarrage ;
- pull-up 10 kΩ sur `/OC` ;
- USB-A femelle ;
- USBLC6-2SC6 pour D+/D- ; brochage SOT23-6 : 1/6 = I/O1, 2 = GND, 3/4 = I/O2, 5 = VBUS.

Le firmware active VBUS seulement après initialisation de la chaîne 74HC595. Une surintensité active `/OC`, coupe AUX3 et verrouille le port jusqu'au prochain redémarrage.

## Broches et ressources

| Ressource | Fonction V4.3.2 |
|---|---|
| GPIO19 | USB D- |
| GPIO20 | USB D+ |
| AUX3 du registre 74HC595 | Enable du TPS2051B |
| bit libre 49 du 74HCS165 de patch | `/OC` actif bas |
| GPIO42 | reste libre pour la future entrée MIDI UART |
| UART0 GPIO43/44 | programmation et console pendant l'utilisation USB Host |

Le PHY USB natif est affecté au rôle Host dans ce firmware. La programmation et la console restent disponibles sur UART0 GPIO43/44 via le connecteur 1×4 de la carte USB. Pour reflasher par USB natif, il faut couper/déconnecter la carte Host et utiliser une configuration de firmware adaptée.

## Protocole Legacy

À la connexion, le synthé envoie :

```text
B0 00 00   Reset
B0 00 01   Layout X-Y
```

Dans le layout X-Y, la numérotation suit la référence Novation : la ligne supérieure vaut `00h…07h` et la ligne inférieure `70h…77h`.

- grille 8 × 8 : numéro de note `(ligne × 16) + colonne`, avec la ligne supérieure numérotée 0 ;
- boutons latéraux : colonne logique 8 (`08h…78h`) ;
- boutons supérieurs : Control Change 104 à 111 ;
- la vélocité d'un Note On/CC définit la couleur de LED.

Couleurs utilisées : éteint, rouge faible/fort, vert faible/fort, jaune, orange et ambre.

## Commandes communes supérieures

Le mapping respecte les libellés du Launchpad :

| Bouton | Action |
|---|---|
| Up | `Shift`, momentané |
| Down | `Clear`, momentané |
| Left | Run/Stop du séquenceur mélodique |
| Right | Reset du séquenceur mélodique |
| Session | page DRUM |
| User 1 | page RHYTHM |
| User 2 | page SEQ |
| Mixer | page MIX |

## Page DRUM

La grille contient quatre pistes de seize pas :

```text
Kick  : lignes 1–2
Snare : lignes 3–4
Hats  : lignes 5–6
Perc  : lignes 7–8
```

- pad : active/désactive le pas ;
- `Shift` + pad : active/désactive l'accent ;
- `Clear` + pad : efface toute la voix concernée.

Boutons latéraux :

1. mute Kick ;
2. mute Snare ;
3. mute Hats ;
4. mute Perc ;
5. active/désactive les motifs Launchpad ;
6. force Accent ;
7. efface les quatre motifs ;
8. Fill momentané.

Les motifs Launchpad s'ajoutent aux motifs euclidiens et utilisent la même horloge RHYTHM. Ils ne remplacent pas la normalisation externe : un câble de trigger reste prioritaire sur la voix correspondante.

## Page RHYTHM

Les deux premières lignes règlent `Length`, les deux suivantes `Fill`, puis deux lignes règlent `Rotate`. Les deux dernières lignes affichent l'aperçu calculé et ne modifient pas de paramètre.

Boutons latéraux :

- 1 à 4 : sélection Kick/Snare/Hats/Perc ;
- `Shift` + 1 à 4 : mute de la piste RHYTHM ;
- `Clear` + 1 à 4 : abandonne les réglages virtuels Length/Fill/Rotate de la voix et rend immédiatement la main aux potentiomètres ;
- `Shift` + `Clear` + 1 à 4 : rend le mute correspondant à l'interrupteur physique ;
- 5 : x2 ;
- 6 : /2 ;
- 7 : Swing ;
- 8 : Run.

## Page SEQ

- lignes 1–2 : sélection et cycle `Off → On → Accent → Slide` des seize pas ;
- `Shift` + pas : sélection sans changer le mode ;
- lignes 3–7 : hauteur du pas sélectionné sur trois octaves ;
- dernière ligne : Run, Reset, paraphonie, direction, longueur −/+, octave −/+.

## Page MIX

Les huit colonnes sont des faders virtuels :

1. Cutoff ;
2. Resonance ;
3. Drive ;
4. VCO1 Level ;
5. VCO2 Level ;
6. Delay Mix ;
7. Chorus Amount ;
8. Master.

`Shift` + bouton latéral remet le paramètre correspondant à sa valeur de départ.

## Coexistence avec la façade

Les switches pilotés par le Launchpad utilisent un override à trois états :

- `Follow` : suit l'interrupteur physique ;
- `On` : forcé actif par la surface ;
- `Off` : forcé inactif par la surface.

Les paramètres continus utilisent une **reprise douce** : une valeur choisie sur le Launchpad reste prioritaire jusqu'à ce que le potentiomètre physique atteigne ou franchisse cette valeur, avec une fenêtre de reprise de 2,5 %. Cela évite que le balayage ADC n'écrase immédiatement un fader ou une valeur euclidienne virtuelle.

`Clear` lors de l'action rend un switch à la façade (`Follow`). Au débranchement du Launchpad, les overrides de switches et de paramètres continus sont libérés automatiquement ; les motifs 4 × 16 restent en mémoire RAM jusqu'au redémarrage.

## Séquence de mise sous tension et défaut

1. le signal matériel `PATCH_OE_N` maintient en haute impédance les registres `/CS ADC`, `AUX` et les registres de sélection de source patch ;
2. le pull-down 100 kΩ maintient le TPS2051B désactivé ;
3. le firmware charge une image sûre (`/CS` inactifs, AUX à zéro, aucune source patch), puis libère `PATCH_OE_N` ;
4. le client USB-MIDI est enregistré avant l'activation de VBUS ;
5. AUX3 active VBUS ;
6. si `/OC` tombe à zéro, AUX3 est immédiatement coupé et reste verrouillé jusqu'au redémarrage.

Le signal `/OC` traverse la broche 12 du connecteur de façade patch puis arrive sur D1 du dernier 74HCS165, soit le bit logique 49. Les 49 destinations de patch occupent les bits 0 à 48.

## Validation physique à effectuer

- contrôler 5 V à vide puis avec le Launchpad branché ;
- vérifier la détection de `/OC` par surcharge contrôlée avec alimentation limitée ;
- contrôler D+/D- à l'oscilloscope si l'énumération est instable ;
- vérifier que le Launchpad s'éteint lorsque le firmware coupe AUX3 ;
- valider le connecteur USB-A et son empreinte mécanique avant commande du PCB.

## Limitations assumées

- un seul périphérique USB direct, sans hub dans cette version ;
- uniquement Launchpad Mini Legacy / Launchpad compatible Legacy ;
- pas de vélocité de frappe ni d'aftertouch ;
- pas encore d'enregistrement persistant des motifs Launchpad ;
- pas encore de clavier MIDI générique, MIDI DIN/TRS ou conversion MIDI-vers-CV.

## Sources de conception

- Novation, *Launchpad S Programmer's Reference Guide* : protocole X-Y, notes, CC et couleurs.
- Novation, pages de téléchargement Launchpad MK1/MK2.
- Espressif, *ESP32-S3 Hardware Design Guidelines* et *USB Host API*.
- Texas Instruments, fiche TPS2051B.
- STMicroelectronics, fiche USBLC6-2SC6.
