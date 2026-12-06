# Étage analogique — filtre SSI2164 en sortie de DAC

Le seul ajout analogique qui vaille ici : c'est le filtre qui s'entend, bien
plus que le VCO ou le VCA.

## Le circuit

Ce n'est pas une conception maison. C'est le **circuit de référence du
fabricant** — Sound Semiconductor, fiche technique SSI2164 rév. 3.4, figure 12,
« 3-Pole State Variable Filter with Resonance ». Il utilise les quatre cellules
de gain du composant : trois intégrateurs et un amortissement.

Le brochage a été vérifié sur la fiche, pas supposé :

| Broches | Fonction |
|---|---|
| 1 | MODE (classe A si résistance vers V+, classe AB si ouverte) |
| 2, 7, 10, 15 | IIN 1 à 4, entrées de courant référencées à la masse |
| 3, 6, 11, 14 | VC 1 à 4, ports de commande, −33 mV/dB |
| 4, 5, 12, 13 | IOUT 1 à 4, sorties de courant |
| 8 / 9 / 16 | GND / V− / V+ |

## Ce que ça évite

La constante de **−33 mV/dB** rend la réponse exponentielle **par construction**.
Sur un OTA classique (LM13700), il faudrait un convertisseur exponentiel à paire
appairée, avec sa résistance tempco introuvable et son réglage. Ici, rien.

Mieux : la fiche autorise à piloter le port de commande **directement depuis un
DAC à sortie tension et basse impédance**. Aucun ampli-op d'adaptation.

| Commande | Plage | Effet |
|---|---|---|
| **F** | 0 → 2,048 V | environ 22 Hz → 22 kHz, soit dix octaves |
| **Q** | 0 → 1,75 V | amortissement maximal → auto-oscillation |

Le MCP4822 a une référence interne de **2,048 V** en gain ×1. La correspondance
est exacte : les douze bits couvrent pile la plage utile, sans mise à l'échelle.

## Les pièges signalés par la fiche, et traités

1. **Zeners tête-bêche BZX85C2V7** sur la boucle principale. Sans elles,
   l'inversion de phase du TL07x verrouille la boucle du filtre. C'est écrit
   noir sur blanc dans la fiche.
2. **Diodes 1N4148 tête-bêche** pour caler l'amplitude d'auto-oscillation vers
   1,8 Vrms.
3. **Cx** compense l'exaltation du Q dans l'aigu. 220 pF est un point de départ,
   à ajuster à l'oreille.
4. **Réseau 220 Ω / 1200 pF** sur chaque entrée de courant : stabilité du cœur de
   gain.
5. **Condensateurs d'intégration en C0G/NPO.** Ce sont eux qui fixent la coupure ;
   un X7R dériverait avec la tension et la température.

## Les quatre sorties simultanées

La structure KHN donne HP, UBP, LBP et LP **en même temps**. Un CD4052 choisit
laquelle sort, piloté par les **quatre sorties libres de la chaîne 595** — celles
du second registre de /CS, dont douze seulement servent aux tranches. Aucun GPIO
supplémentaire.

Le même 4052 aiguille le chemin audio : filtre en circuit ou court-circuité selon
l'interrupteur **Analog** de la tranche VCF.

## Côté firmware

- Nouveau module `analog.cpp` : pilote le MCP4822 et la sélection de mode.
- **Le /CS du DAC est sur GPIO 41**, pas sur la chaîne 595. Passer par le
  registre à décalage aurait limité le rafraîchissement à 150 Hz, ce qui
  s'entendrait comme un escalier sur une enveloppe de filtre rapide.
- Les CV sont rafraîchies **une fois par bloc audio, soit 750 Hz**, avec un RC de
  340 Hz sur chaque sortie pour lisser les marches restantes. C'est le compromis :
  plus souvent, on encombrerait le bus SPI partagé avec les MCP3208.
- En mode analogique, **le SVF numérique est court-circuité**. Filtrer deux fois
  écraserait le spectre et rendrait le SSI2164 inaudible ; le numérique ne fait
  plus que produire les tensions de commande.

Deux erreurs d'ordonnancement ont été corrigées en cours de route : `analog::init()`
déclarait son périphérique SPI **avant** que le bus ne soit initialisé, et
`set_mode()` touchait la chaîne 595 depuis la tâche audio, en concurrence avec la
tâche des commandes. Le mode est maintenant lu et appliqué par la tâche des
commandes uniquement.

## Ce que ça coûte

| | |
|---|---|
| Composants | SSI2164, MCP4822, 2× TL074, CD4052, convertisseur ±12 V, passifs |
| Coût | environ **55 à 90 €**, carte comprise |
| GPIO | 1 (le /CS du DAC). Il reste GPIO 42 en réserve. |
| **Alimentation** | **une alimentation symétrique ±12 V, absente de la machine jusqu'ici** |

Le convertisseur ±12 V est le point qui mérite attention : c'est un module à
découpage, et son bruit se retrouverait dans l'audio sans le filtrage LC prévu au
schéma. Si le résultat déçoit à l'oreille, l'alternative est une alimentation
linéaire symétrique séparée.

## Limite assumée

**L'étage est mono.** La voie droite du PCM5102A passe non filtrée. Une version
stéréo demanderait un second SSI2164, un second jeu d'intégrateurs et un
appairage soigné des condensateurs — pour un gain douteux sur une machine dont
le moteur est monophonique.
