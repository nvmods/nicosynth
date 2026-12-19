# NicoSynth BIONIC — double VCA LM13700 R01

Variante distincte d'un VCA à AS3360 : ce n'est pas un remplacement broche à broche.
Choix de prototype sur plaque à pastilles : rails Eurorack ±12 V, CV 0–5 V, audio nominal ±5 V, deux voies indépendantes et couplées en continu.

- Schéma PDF : voie 1, correspondance avec voie 2, alimentation et nomenclature.
- BOM CSV : quantités et référence de chaque composant.
- Connexions CSV : liste des broches et noms de nets ; NC signifie ne pas raccorder.
- generate.py : source reproductible du PDF et des CSV (Python 3, reportlab).

Le LM13700 comporte deux OTA. Une moitié du TL074 convertit le CV en courant par un PNP et une autre moitié convertit le courant audio de l'OTA en tension. Pour CV = 5 V et RV1 au maximum, IABC vaut environ 105 µA (courant de base PNP et réglage d'offset négligés). L'entrée audio est atténuée par 100 kΩ / 220 Ω. Le gain nominal est voisin de l'unité avec Rf = 220 kΩ. R3/R12 15 kΩ limitent le courant de commande même en cas de défaut. Les potentiomètres de CV sont des atténuateurs ; ils ne génèrent pas de CV autonome. Le réglage de fermeture par trimmer traite une partie du décalage d'entrée, pas toutes les causes de fuite de signal.

**Statut :** schéma de principe avec brochages vérifiés et calculs nominaux ; pas de validation SPICE, ERC ni test matériel. Vérifier la stabilité, le gain, le bruit, la distorsion, les offsets et l'extinction avant utilisation définitive. Vérifier le brochage E/B/C de chaque transistor selon son fabricant. Alimentation limitée en courant lors du premier essai, hors du rack si possible.

Datasheet : https://www.ti.com/lit/ds/symlink/lm13700.pdf
