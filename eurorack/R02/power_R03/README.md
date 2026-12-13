# NicoSynth R03 — alimentation hybride économique 90 W

**HYBRID_V2, candidat non qualifié. Remplace la version Traco de la PR17.**
Le bus NS_BUS12 est conservé. La carte NS_PSU90 est maintenant une conception à
composants traversants économiques. Le générateur produit les schémas, BOM, nets,
empreintes locales et un PCB de placement **non routé** pour l'alimentation.
Le panneau P03 est volontairement bloqué jusqu'à revue du routage et DRC/ERC
des sources. Ne pas commander cette version, ni utiliser l'ancien build Traco.

## Architecture et objectifs

Bloc de PC portable externe 90 W, 19–20 V DC (étiquette, polarité et connecteur
à vérifier; broche d'identification Dell/HP non utilisée). Aucun 230 V interne.
Entrée protégée par fusible temporisé et diode Schottky série. Interrupteur DC
externe correctement dimensionné. Ne jamais connecter deux PSU en parallèle.

| Rail | Cible initiale continue | Architecture |
|---|---:|---|
| +12 V | 1 A | LM2596T-ADJ + L7812CV |
| -12 V | 0,5 A | LM2576HVT-ADJ inverseur + L7912CV |
| +5 V | 1 A | LM2596T-5.0 + filtre LC amorti |

Total 23 W utiles; ne pas assimiler la puissance du bloc 90 W à la puissance
disponible sur les rails. Les deux diviseurs 1 k / 11,6 k donnent 15,498 V
en valeur nominale (référence 1,23 V). Le rail négatif de l'inverseur est
PRE_N, pas GND. L'inductance relie SW_N au GND système, la diode a son
anode à PRE_N et sa cathode à SW_N, le condensateur 2200 µF a son positif
à GND. Le potentiel vu par le LM2576HV est environ 35 V. Utiliser uniquement
la variante HV et une diode >= 60 V; vérifier les transitoires réels. Le
schéma est dérivé de la topologie TI figure 8-1, avec diviseur ajustable
explicite (ne pas câbler FB directement à GND pour la version ADJ).
La valeur 0,5 A est un objectif à valider, pas une garantie du constructeur
à -15,5 V. L'inductance 68 µH, les capacités et leur ESR sont des valeurs
initiales de calcul. Vérifier la saturation au courant limite du switch,
l'échauffement, le démarrage, la stabilité et les marges de régulation
au VIN minimal avec la chute de D1; réviser si nécessaire.

Dissipation linéaire nominale : 3,5 W sur 7812 et 1,75 W sur 7912.
Dissipateurs nécessaires, dimensionnés selon la température ambiante,
la résistance thermique et le courant continu. **Les languettes du
LM2576HV et du 7912 ne sont pas au GND système.** Ne pas les monter
sur un dissipateur commun conducteur non isolé; vérifier la résistance
d'isolement et les vis. Ne pas relier la pince de masse d'un oscilloscope
à PRE_N ou -12 V.

Les fusibles, diodes de protection et LED de présence sont intégrés au PCB.
F1 T3,15 A, F2/F4 F1,25 A, F3 F0,75 A : valeurs provisoires à coordonner
avec l'appel de courant, les courants de défaut, le pouvoir de coupure DC
et les fils. GND jamais fusiblé. D1 SB560 série dissipera de la chaleur;
contrôler son dimensionnement. Les diodes de décharge des 78xx/79xx sont
prévues. Aucun dispositif indépendant de surtension de précision n'est
encore validé; les protections internes et les fusibles ne suffisent pas
à qualifier une alimentation de modules coûteux. Étudier aussi les
transitoires et éventuelles inversions de rails sous charges asymétriques.

## Cartes et commande

- NS_PSU90 : placement candidat 240 × 130 mm. Empreintes fusibles et inductances
  génériques, à confirmer sur les références effectivement achetées.
- NS_BUS12 : 250 × 40 mm, douze prises IDC 16 broches détrompées.
  1–2 = -12 V (rouge), 3–8 GND, 9–10 +12 V, 11–12 +5 V,
  13–16 CV/GATE non câblés.
- P03 : un exemplaire de chaque carte par panneau, cinq panneaux par commande.
  PCB FR4 1,6 mm, deux couches, cible cuivre fini 70 µm (2 oz) par face,
  à spécifier au fabricant. Dimensions finales à calculer après routage.
- Distribution en étoile depuis PSU : sorties +12/GND, GND/-12, +5/GND
  vers entrée bus -12/GND/+12/+5. Vérifier chaque nappe et son liseré rouge.
  Une alimentation peut desservir plusieurs bus si le bilan par rail le
  permet. Aucun couplage des sorties de plusieurs alimentations.

## Génération (KiCad Command Prompt)

```bat
python -m unittest test_power_design
python power_design.py --out build_hybrid_v2
```

Sans pcbnew, générer schémas et tables uniquement :
```bat
python power_design.py --design-only --out build_hybrid_schemas
```

Le code retour 2 est attendu (non qualifié). Les schémas sont organisés en sept étages fonctionnels (A2 pour le PSU,
A3 pour le bus), avec symboles usuels, fils orthogonaux, jonctions et labels
pour les rails distribués. Les broches viennent de la même table que les
pads. Un audit géométrique des connexions précède l'export KiCad, puis la
netlist native doit confirmer la parité électrique. Ce ne sont pas des
simulations. Les rapports permettent de
comparer l'inventaire des nets. Le bus est un routage candidat; le PSU
n'a pas de pistes et son statut UNROUTED est explicite.

### Travail restant avant P03

Routage à terminer sur la carte source, pas le panneau : boucles rapides
courtes (switch, diode, condensateurs et inductance), séparation du retour
de commutation et de la masse analogique, plans de cuivre et thermique,
feedback Kelvin hors des nœuds SW, dégagement des dissipateurs et
composants, contrôle DFM 2 oz. Les positions proposées ne sont pas un
placement validé. La validation doit relire les nets du PCB routé, vérifier
DRC/ERC natifs et les empreintes exactes, et documenter la revue avant de
lever le blocage de generer_p03.py. Ne pas modifier le rapport à la main
pour contourner ce verrou. Aucune conversion EAGLE ni Gerber de production
à ce stade. Tests natifs non exécutés dans ChatGPT.

## Recette

Compléter budget_rails.csv à partir des données constructeur ou de mesures
réelles (initialement 750 / 375 / 750 mA maximum par rail avec 25 % de
réserve). Le nombre de prises n'est pas le nombre de modules alimentables.
Démarrer sans module, avec une source de labo limitée en courant. Vérifier
polarité et tensions à chaque IDC, absence de tension sur CV/GATE, puis
charger progressivement chaque rail et simultanément. Mesurer température,
ripple, chutes de tension, démarrage/arrêt et fonctionnement des protections.
Ne pas brancher de modules avant validation sur charges de test.

## Références techniques

- TI LM2576/HV : https://www.ti.com/lit/ds/symlink/lm2576.pdf
  (figure 8-1, sections 5, 8.1.9, 8.4)
- TI LM2596 : https://www.ti.com/lit/ds/symlink/lm2596.pdf
- ST L78 : https://www.st.com/resource/en/datasheet/l78.pdf
- ST L79 : https://www.st.com/resource/en/datasheet/l79.pdf
- Doepfer A-100 : https://doepfer.de/faq/a100_faq.htm
