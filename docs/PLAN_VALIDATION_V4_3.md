# Plan de validation — matrice de patch V4.3

## 1. Prototype réduit obligatoire

Construire d'abord une carte 4 sorties × 8 entrées avec les mêmes composants et longueurs de câbles représentatives. Le firmware `banc_matrice` peut être limité par constantes pour ce prototype.

## 2. Mesures statiques

- `/OE` doit rester haut pendant le reset et le boot.
- Toutes les gates doivent être à 0 V avant activation du firmware.
- Entrée libre : proche de 3,3 V.
- Entrée reliée à la source active : cible proche de 0,21 V.
- Entrée reliée à une source inactive : proche de 3,3 V.
- Vérifier l'absence de courant significatif entre deux sorties inactives raccordées ensemble.

## 3. Fan-out

Raccorder une source successivement à 1, 2, 4, 8, 12 puis 15 entrées. Mesurer la tension au pire nœud logique et vérifier qu'elle reste inférieure à 0,66 V lorsque la source est active. Le seizième branchement doit être considéré hors spécification tant qu'il n'a pas été validé avec marge sur température et tolérances.

## 4. Dynamique

- Brancher/débrancher rapidement pendant le balayage.
- Tester des câbles courts et longs.
- Vérifier qu'aucune destination fantôme n'est validée.
- Mesurer le délai entre insertion et routage DSP ; cible 30–40 ms.
- Tester une source vers plusieurs entrées pendant au moins 30 minutes.

## 5. Conflits

- Relier deux sorties à une entrée avec un multiple.
- Vérifier que le firmware annonce le conflit et déconnecte la destination.
- Vérifier qu'aucun composant ne chauffe.
- Retirer une des sorties et contrôler le retour automatique au routage valide.

## 6. Robustesse externe

Ces essais sont à faire avec alimentation limitée en courant, résistance de sécurité supplémentaire et instrumentation adaptée :

- +12 V appliqué sur une entrée ;
- −12 V appliqué sur une entrée ;
- +12 V puis −12 V appliqué sur une sortie, MOSFET actif et inactif ;
- décharge électrostatique contrôlée sur une pointe de jack ;
- coupure de masse patch.

La présence des résistances et clamps ne transforme pas la carte en équipement Eurorack certifié. Aucun PCB final ne doit être commandé avant validation de ces scénarios.

## 7. Validation logicielle

- zéro câble ;
- une liaison ;
- une sortie vers plusieurs destinations ;
- conflit multi-sorties ;
- compatibilité Audio / Modulation / Gate ;
- redémarrage avec câbles déjà présents ;
- stress simultané du séquenceur, de l'affichage et du balayage.
