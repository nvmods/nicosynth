# NicoSynth R03 — alimentation 90 W et bus Eurorack

**Candidats non qualifiés.** Ce sous-projet ne touche pas aux modules P00/P01/P02 ni aux corrections DRC en cours. P03 est une commande indépendante de cinq panneaux : un NS_PSU90 + un NS_BUS12 par panneau, soit 5 alimentations et 5 busboards nus (60 prises au total). Ne peupler initialement qu'une alimentation et un ou deux busboards.

## Architecture

Bloc portable externe 90 W, 19/19,5/20 V DC, courant nominal >= 4,5 A (vérifier l'étiquette, les deux conducteurs de puissance, la polarité et le connecteur; ne pas relier la broche d'identification Dell/HP). Aucun 230 V dans le boîtier. Utiliser uniquement un bloc intact, certifié, avec sortie basse tension de sécurité. Ni la puissance nominale ni la forme du connecteur ne suffisent à valider sa compatibilité.

Bloc DC -> protection externe obligatoire (fusible DC, inversion, interrupteur) -> NS_PSU90 -> fusibles de rails externes -> distribution en étoile vers NS_BUS12. Un seul PSU par ensemble de busboards; ne jamais mettre les sorties de PSU en parallèle.

| Rail | Cible continue à valider | Convertisseur |
|---|---:|---|
| +12 V | 2 A | Traco THL 30-2412WI (12 V / 2,5 A, entrée 9–36 V) |
| -12 V | 1,5 A | Second THL 30-2412WI, sortie isolée référencée à GND par VOUT+ |
| +5 V | 1 A | Traco TSR 2-2450 (5 V / 2 A, entrée 6,5–36 V) |

Cible 47 W de sortie. Avec hypothèse pessimiste de rendement global 80 %, 58,75 W absorbés, environ 3,1 A sous 19 V. Ce n'est pas une garantie de fonctionnement; mesure sous charges simultanées et à chaud obligatoire. Les convertisseurs ont des limites individuelles supérieures aux cibles; les sorties ne doivent pas être chargées à leur maximum simultané, et un fusible ne constitue pas un limiteur de courant précis.

Les sorties isolées des THL permettent de définir les deux polarités sans convertisseur inverseur discret. Le retour des trois sorties est commun au retour du bloc, via le PCB (pas d'isolation galvanique globale du synthé). Remote et Trim des THL laissés ouverts conformément à la fiche technique. C4 sur le rail négatif : **borne positive à GND, borne négative à -12 V**. Les deux THL ont un découplage 47 µF + 100 nF. Le +5 V a aussi 47 µF + 100 nF et le TSR un condensateur d'entrée 22 µF/50 V. Vérifier la capacité cumulée de tous les modules et bus par rail (THL single 12 V : 1250 µF max; TSR 5 V : 600 µF max, valeurs datasheet). Aucun condensateur électrolytique additionnel sur NS_BUS12 V1, pour garder une réserve de charge capacitive. Pas de LED de rail sur cette version; mesure sur borniers, indicateurs optionnels externes.

Les protections internes des convertisseurs ne remplacent pas la protection de l'ensemble ni un circuit indépendant de surtension de précision. La protection d'entrée et les fusibles de sorties sont **sur le faisceau, pas sur le PCB**. Ne pas les omettre. Le filtrage audio/EMI reste à qualifier, et pourra nécessiter le filtre d'application recommandé par Traco; le ripple annoncé n'est pas une mesure sur ce prototype.

## Faisceau obligatoire (à valider avant commande)

- Adaptateur mécanique correspondant au bloc 90 W existant, câble et connecteur DC >= 5 A continus.
- Interrupteur DC >= 5 A et fusible d'entrée temporisé 4 A, avec porte-fusible et pouvoir de coupure prévus pour la tension/courant DC disponibles. Calibre initial, à revoir suivant appel de courant, température et protection des câbles.
- Protection anti-inversion en série côté positif : module ideal-diode MOSFET pour 19–20 V DC, tension admissible >= 30 V (préférer 40 V ou plus), >= 5 A continus, à caractériser (sens, chute, température, limitation d'appel de courant). Ne pas substituer une simple diode en court-circuit sur l'entrée. Un montage discret non vérifié n'est pas fourni.
- Fusibles DC externes sur les trois rails avant étoile (calibres initiaux +12 V 2,5 A, -12 V 2 A, +5 V 1,25 A). Ne pas fusibler GND. Le choix définitif doit protéger les borniers, conducteurs et modules dans les conditions de défaut réelles.
- Câbles courts de section indicative 0,75–1 mm² pour les rails et GND, bornes d'extrémité adaptées. Vérifier le courant continu et la température admissibles. Liaison GND suffisante pour le retour combiné +12 V et +5 V. Distribution en étoile depuis PSU; pas de chaînage de busboards, aucune connexion de sorties de deux PSU ensemble.
- Le retour est commun : ne pas attacher arbitrairement -12 V à un châssis, à une masse d'oscilloscope reliée à la terre ou au blindage USB. Vérifier les liaisons de masse du boîtier, MIDI et audio avant mise en service.

NS_PSU90 : J1 entrée DC **déjà protégée**, 1 VIN+, 2 GND. J2 1 +12, 2 GND; J3 1 GND, 2 -12; J4 1 +5, 2 GND. Rassembler les rails via le faisceau fusible vers J1 du bus. NS_BUS12 J1 1 -12, 2 GND, 3 +12, 4 +5. Vérifier chaque connexion par continuité, étiquette et multimètre avant insertion des nappes.

## Bus standard

NS_BUS12 : 250 x 40 mm, 12 IDC 2x8 détrompés. Les broches 1-2 sont -12 V (côté liseré rouge), 3-8 GND, 9-10 +12 V, 11-12 +5 V. 13-14 (CV) et 15-16 (GATE) **individuellement non raccordées**, pas de bus de signaux partagés. Compatible en principe avec les nappes Eurorack 16->10 et 16->16; confirmer la polarité et le détrompage des nappes réelles avant insertion. Ne pas forcer une nappe inversée. Les deux couches de cuivre du bus portent des pistes d'alimentation parallèles. Aucune tension supérieure à 20 V dans le synthé.

NS_PSU90 : 150 x 90 mm, composants traversants. Empreintes THL et TSR fournies d'après les dimensions datasheet; contrôle à l'échelle 1:1 sur pièces réelles obligatoire. Les schémas sont des représentations de brochage et de câblage générées depuis la même table de nets que le PCB; ils ne constituent pas une simulation ni un modèle électrique interne des convertisseurs. Ne jamais utiliser F8 sur P03.

### Fabrication

P03 : FR4 1,6 mm, deux couches, **70 µm (2 oz) sur les deux couches de cuivre finies**. Ce poids doit être spécifié au fabricant, le générateur ne le force pas dans le stackup KiCad. Vérifier courant/échauffement et règles DFM 2 oz (largeur/espacement, perçages métallisés). Détourage par mousebites repris du panneau R03; 8 ponts attendus, retrait vers les chutes 0,9 mm, contrôler le cuivre près des trous et l'encombrement. Estimation de panneau 264 x 151 mm hors tolérances, dimensions exactes dans rapport.json. Le PCB P03 est un multidesign à déclarer comme tel.

## Génération (KiCad Command Prompt 10)

Depuis eurorack/R02/power_R03 :
```bat
python -m unittest test_power_design
python power_design.py --out build_power
python generer_p03.py --build build_power --out build_p03
```

Le premier générateur crée les deux PCB KiCad, les schémas natifs, les empreintes locales, les BOM/NETS CSV, les rapports DRC/ERC et vérifie les partitions de broches connectées des PCB sérialisés et des netlists de schéma. Les symboles de brochage ont des broches passives; l'ERC ne prouve pas les tensions ou le comportement interne des convertisseurs. Pour prévisualiser seulement les schémas sans pcbnew : python power_design.py --design-only --out build_design. Le code retour 2 signifie candidat non validé, consulter les rapports. Le second script n'accepte les PCB que si leur génération et parité sont présentes; il ne transforme pas un DRC en réussite. Le panneau peut rester candidat malgré des violations, pas de Gerbers automatiques.

Sorties attendues :
- build_power/NS_PSU90/NS_PSU90.kicad_pcb et .kicad_sch
- build_power/NS_BUS12/NS_BUS12.kicad_pcb et .kicad_sch
- build_power/rapport_power.json
- build_p03/NicoSynth_R03_P03_POWER_2L_2OZ_NON_QUALIFIE.kicad_pcb
- build_p03/rapport.json, DRC_PANEL.txt, sources/

Les générateurs et les tests n'ont pas été exécutés nativement ici. Aucune qualification de fabrication ni compatibilité EAGLE 7.7 revendiquée. Attendre la recette des cartes avant conversion/commande.

## Recette impérative (avant tout module)

1. Contrôler DRC/ERC, parité, cuivre 2 oz, entraxes, polarité des condensateurs et composants. Inspecter le Gerber et les dégagements de chaque perçage. Vérifier les valeurs de fusible et protection.
2. Contrôler l'étiquette du bloc et sa tension/polarité au multimètre; première mise sous tension sur alimentation de laboratoire limitée en courant si possible, **sans modules Eurorack**.
3. Contrôler à vide les trois rails aux borniers puis à chaque IDC du bus. Le -12 V doit être négatif par rapport à GND, jamais -12 par rapport à +12. Vérifier l'absence de tension sur CV/GATE.
4. Charger progressivement chaque rail puis simultanément (charges électroniques ou résistances de puissance correctement dissipées). Cibles 2 A / 1,5 A / 1 A. Surveiller tension à l'extrémité du bus, chute, stabilité, ondulation à l'oscilloscope et températures. Viser +/-3 % sur les rails à toutes les prises, valider selon les spécifications des modules. Contrôler les régimes transitoires, l'appel de courant et la séquence de démarrage/arrêt.
5. Contrôler les protections sous défaut sur banc avec limite de courant; ne jamais provoquer un court-circuit avec un module branché ni manipuler le 230 V. Ne pas relier une pince de masse d'oscilloscope à -12 V.
6. Renseigner budget_rails.csv avec valeurs constructeur ou mesures en mA par rail; additionner par rail et garder 25 % de marge (charge continue de départ <= 1500/1125/750 mA jusqu'à validation thermique). Les 24 prises de deux busboards n'impliquent pas 24 modules quelconques alimentables. Alimenter un module à la fois et vérifier les tensions avant extension.

## Sources techniques

- Traco THL 30WI, fiche technique : https://www.tracopower.com/thl30wi-datasheet (pinout et empreinte p.5, protections et capacitive load p.2–3).
- Traco TSR 2 : https://www.tracopower.com/products/tsr2.pdf (brochage p.4, capacité et protection p.2).
- Doepfer A-100 : https://doepfer.de/faq/a100_faq.htm et https://doepfer.de/a100_man/A100_bus_orientation.pdf (nappes et orientation).
