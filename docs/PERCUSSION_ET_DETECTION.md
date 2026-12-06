# Percussions, rythmes euclidiens et détection matricielle

## Tranche DRUM — quatre voix

| Voix | Synthèse | Réglages |
|---|---|---|
| Kick | sinus à chute de hauteur + clic + saturation | Tune, Decay, Drive, 808/909 |
| Snare | oscillateurs désaccordés + bruit filtré | Tune, Snap, Decay |
| Hats | six carrés à rapports inharmoniques + passe-haut, enveloppes ouverte et fermée séparées | Tone, Closed, Open, Choke |
| Perc | clap ou cloche | Tone, Decay, Type |

Les quatre sorties individuelles restent disponibles au patch et sont sommées par défaut dans le mélangeur.

Le commutateur **Accent** est maintenant réellement fonctionnel :

- sur les rythmes internes, il accentue les temps 1, 5, 9 et 13 ;
- sur une entrée Trigger patchée, il accentue chaque coup externe ;
- un coup de charleston accentué utilise l'enveloppe **Open** ;
- un coup non accentué utilise l'enveloppe **Closed** et peut étouffer la queue ouverte si **Hat Choke** est actif.

## Tranche RHYTHM

Quatre générateurs euclidiens pilotent Kick, Snare, Hats et Perc. Chaque voix possède longueur, remplissage et rotation.

Le commutateur **Run** suit maintenant son libellé : fermé/actif = lecture, ouvert = arrêt.

Les commandes d'horloge sont actives :

- **x2** ajoute un second pas entre deux fronts d'horloge ;
- **/2** ne conserve qu'un front sur deux ;
- **x2 + /2** donnent volontairement un rapport net x1 ;
- **Swing** retarde un pas sur deux. En x2, le deuxième pas tombe aux deux tiers de la période, ce qui donne un vrai rapport long/court 2:1.

Sans câble sur les entrées de déclenchement DRUM, le rythme interne est normalisé. Dès qu'un câble est détecté sur une voix, cette voix utilise **uniquement** le trigger externe : le rythme interne n'est plus additionné en parallèle.

## Détection adoptée en V4.3

La V4.2 utilisait une échelle de résistances et les ADC des tranches. Cette approche est désormais archivée. La V4.3 adopte le balayage matriciel :

1. 4 × 74HC595 sélectionnent l'une des 32 sources ;
2. 32 × 2N7002 fournissent une commande open-drain individuelle ;
3. 7 × 74HCS165 lisent les 49 destinations ;
4. le firmware reconstruit le graphe de patch après trois trames stables.

| Élément | V4.2 résistive | V4.3 matricielle |
|---|---|---|
| Mesure | ADC / tension codée | logique active basse |
| Tolérance de résistances d'identification | critique | supprimée |
| Canaux MUX par tranche | 12 commandes | 16 commandes |
| Une source vers plusieurs entrées | dépend de la marge analogique | native, fan-out spécifié |
| Plusieurs sources vers une entrée | tension ambiguë | conflit explicite |
| Réseau actif | réparti sur chaque tranche | centralisé sur la façade patch |

Les 74HC595 ne doivent pas être câblés directement aux jacks : leur `/OE` est global. Les 2N7002 rendent chaque sortie non sélectionnée réellement haute impédance.

Voir `MATRICE_PATCH_V4_3.md` et `PLAN_VALIDATION_V4_3.md`.
