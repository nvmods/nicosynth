# Plan de validation et budget réel

## Ordre de fabrication

Le principe : ne jamais commander les pièces coûteuses — 12 cartes tranche et
13 faces avant — avant d'avoir tué les deux hypothèses qui peuvent faire
s'écrouler le projet.

| Étape | À fabriquer | Coût | Risque éliminé |
|---|---|---|---|
| **0** | DevKit ESP32-S3 + module PCM5102A sur breadboard | ~20 € | Brochage réel, budget CPU |
| **1** | Banc d'identification (4067 + MCP3208 + 2N7002 + 28 résistances + 3 jacks) | ~15 € | **Détection d'ID, câbles multiples** |
| **2** | Une carte tranche complète (VCO 1) | ~110 € | Carte, jacks réels, protection ±12 V |
| **3** | Fond de panier + 2 tranches | ~250 € | **Plan de masse**, chaînes 595/165 sur nappe |
| **4** | Une seule face avant | ~290 € | Mécanique, contre-perçages, ergonomie |

### Étape 0 — ce qu'il faut mesurer

Le temps d'exécution de `render()` sur 64 échantillons. Il doit rester **sous
1,3 ms**, sinon le moteur ne tient pas les 48 kHz avec deux VCO PolyBLEP, un
SVF, un delay de 750 ms et un chorus. Je n'ai jamais pu le mesurer.

Vérifier aussi que le flash par USB natif fonctionne bien avec IO19 et IO20
laissés libres, et que rien ne touche IO33 à IO37 (PSRAM octale).

### Étape 1 — le test décisif

Le firmware est fourni dans `banc_id/`. Il balaie les 16 canaux et affiche, par
ligne : rapport moyen, minimum, maximum, ondulation, ID décodé, écart au nominal,
marge, verdict.

**Critère : les 28 identifiants dans la fenêtre de 0,0099, sans exception.**

Quatre conditions à éprouver, dans cet ordre :

1. Les 28 résistances une à une, à froid puis après 30 min de chauffe.
2. Câble d'un mètre **non blindé**, posé à côté d'une alimentation à découpage.
3. **Trois destinations en parallèle sur une même source.** Le firmware a un
   test dédié : les rapports lus doivent rester identiques. C'est le pari
   architectural du pull-down commuté, et rien d'autre ne peut le confirmer.
4. Un câble branché d'un seul côté : il doit lire `vide`, jamais un ID fantôme.

Le banc signale trois anomalies distinctes : `HORS FENETRE` (écart trop grand),
`BRUIT ELEVE` (l'ondulation dépasse la moitié de la fenêtre — un pic isolé
pourrait faire basculer sur l'identifiant voisin) et `MARGE FAIBLE`.

Achète les résistances R_ID en **1 % et en 0,1 %**. L'écart de prix est de
quelques euros et si la marge se révèle juste, le 0,1 % la triple.

### Étape 3 — le point que je n'ai jamais pu trancher

Le courant d'identification part de `+3V3_PATCH` sur une tranche et revient à
l'`AGND` d'une autre **par le fond de panier**, pas par la manche du câble. Tout
décalage de masse entre tranches s'ajoute directement à la tension mesurée.

Avec deux tranches tu mesures cet offset réel et tu vois s'il mange la marge de
0,0099. C'est la seule vérification qui exige du cuivre.

---

## Budget

Le détail chiffré est dans `bom/Budget_v4_2.xlsx`, calculé sur les quantités
réelles du projet et non estimé au doigt mouillé.

| | Éco | Confort |
|---|---|---|
| Composants et cartes | 600 € | 1 327 € |
| Prototypage (étapes 0 à 4) | 290 € | 290 € |
| Casse et rebuts (10 %) | 60 € | 133 € |
| **Total** | **950 €** | **1 750 €** |

L'écran Sunton n'est pas compté : tu l'as déjà. Sinon il faut ajouter 40 à 55 €.

### Où part l'argent

Trois postes font plus de la moitié du budget :

| Poste | Éco | Confort | Pourquoi l'écart est si grand |
|---|---|---|---|
| **Faces avant** (13) | 130 € | 290 € | PCB noir chez JLCPCB contre alu anodisé sérigraphié |
| **Jacks** (70) | 25 € | 84 € | AliExpress en lot de 100 contre Thonk à l'unité |
| **PCB électronique** | 137 € | 250 € | dépend surtout du nombre de rebuts acceptés |

### Les trois leviers réels

1. **Les faces avant en PCB** plutôt qu'en aluminium : 160 € d'économie. Le
   rendu est très correct en noir mat, et la sérigraphie blanche est nette.
2. **Les jacks en lot** : 59 € d'économie sur 70 pièces. Le risque est la
   qualité du contact ; commande-en dix d'abord et teste-les à l'étape 2.
3. **Les potentiomètres et boutons** : 79 pièces de chaque. Passer du bouton à
   1,10 € au bouton à 0,25 € économise 67 €, et ça ne change rien au son.

À l'inverse, **n'économise pas** sur le MCP3208, les résistances d'ID et le
pull-down 0,1 %. Ce sont eux qui portent la marge de détection, et ils ne pèsent
que 50 € au total.

### Étalement possible

La machine est modulaire au sens propre : le fond de panier accepte **16
tranches** et n'en utilise que 12. Rien n'oblige à tout fabriquer d'un coup.

Un premier jeu VCO 1 + VCF + ENV + MIX + MASTER, soit 5 tranches, donne déjà un
synthé jouable pour environ **450 € en éco**. Les tranches suivantes s'ajoutent
sans rien remettre en cause : le firmware lit `kNumTranches`, et les /CS
inutilisés restent simplement inactifs.

C'est probablement la bonne façon de s'y prendre.
