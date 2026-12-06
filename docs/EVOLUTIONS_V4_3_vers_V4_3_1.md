# Évolutions V4.3 vers V4.3.1 — DRUM / RHYTHM

## Corrections fonctionnelles

1. Le switch `Accent` de DRUM n'est plus détourné comme simple sélection Open Hat. Il pilote un niveau accentué de 1,35 et ouvre le hat sur les coups accentués.
2. Les enveloppes Open/Closed du hi-hat sont séparées ; `Hat Choke` coupe réellement une queue ouverte.
3. Le switch `Run` suit maintenant son libellé : actif = lecture.
4. Les switches `x2`, `/2` et `Swing` de RHYTHM sont lus par le moteur audio.
5. Le pas euclidien 0 est désormais joué immédiatement après Reset, au lieu de commencer au pas 1.
6. La normalisation interne RHYTHM est réellement remplacée, voix par voix, dès qu'un câble externe est détecté.
7. La double déclaration locale de `lfo_reset`, qui empêchait la compilation de `audio.cpp`, a été supprimée.

## Convention d'horloge

- x1 : un pas par front.
- x2 : un pas sur le front, un second à mi-période ; avec Swing, le second est placé aux 2/3.
- /2 : un pas tous les deux fronts.
- x2 + /2 : x1.
