# Firmware — ce qui manquait et ce qui a été écrit

Audit du moteur avant intervention :

| | Avant | Après |
|---|---|---|
| Paramètres lus par le moteur | 31 / 83 | **83 / 83** |
| Destinations de patch résolues | 12 / 42 | **42 / 42** |
| Sources produisant une valeur | 16 / 28 | **28 / 28** |
| Interrupteurs de façade agissant sur le son | 0 / 49 | **49 / 49** |
| Sorties du séquenceur réellement jouées | 2 / 6 | **6 / 6** |

Les 12 sources ajoutées en V4.2 renvoyaient **silencieusement zéro** : `SourceFrame`
n'avait pas de champ pour elles et `source_value()` tombait dans son `default`.
Un câble branché sur S&H OUT se serait comporté comme un câble débranché, sans
le moindre message d'erreur. C'est le genre de panne qui coûte une soirée de
mesures à l'oscilloscope. `SourceFrame` et `source_value()` sont désormais
générés depuis `machine.py` : ajouter une source sans son champ devient
impossible, le générateur refuse.

---

## 1. Le séquenceur

L'ancien tenait en 29 lignes : huit notes écrites en dur, aucun lien avec les
paramètres `SeqStep*`, et surtout un `vTaskDelay()` entre chaque pas.

**Le problème du `vTaskDelay()`** : le tick FreeRTOS vaut 1 ms. À 180 BPM en
doubles-croches, un pas dure 83 ms — le jitter dépassait donc 1 %, largement
audible sur des notes courtes. L'horloge est maintenant un accumulateur de phase
dans `render()`, cadencé à l'échantillon.

Ce qui a été écrit :

- **16 pas**, hauteur par potentiomètre, **quantifiée au demi-ton sur 3 octaves**.
  Sans quantification, régler un potard sur une note juste est un exercice de
  patience.
- **Mode par pas**, cyclé par le poussoir du pas : `Off → On → Accent → Slide`.
  Aucun matériel supplémentaire, les huit poussoirs de chaque tranche suffisent.
- **Longueur** 1 à 16, **sens** avant / arrière / ping-pong / aléatoire, **swing**
  (un pas sur deux allongé, le suivant raccourci d'autant).
- **Slide** : gate maintenu et glissando entre les deux hauteurs.
- **Horloge externe** : un câble sur CLOCK IN prend le pas sur le tempo interne,
  un front montant par pas. RESET IN remet la tête à zéro.
- **Seconde tête de lecture** décalée d'une demi-longueur, qui alimente CV 2 et
  Gate 2. C'est un canon à deux voix sur le même motif, **pas** un second motif
  indépendant — il faudrait seize potentiomètres de plus.
- **CLOCK OUT** : impulsion de 5 ms, patchable vers le Clock In du LFO ou le Trig
  de RANDOM sans consommer la sortie Gate.

## 2. Les modules jamais implémentés

**VCA** — gain, CV, offset, réponse linéaire ou exponentielle, saturation,
bypass. La réponse exponentielle n'est pas une coquetterie : l'oreille perçoit
le volume en décibels, un VCA linéaire semble ne rien faire sur les trois quarts
de sa course.

**RANDOM** — échantillonneur-bloqueur, générateur aléatoire, limiteur de pente.
L'interrupteur *Quantize* fait tomber la tension retenue sur un demi-ton, ce qui
rend le hasard jouable au lieu de produire des micro-intervalles. *Prob* décide
de la probabilité qu'un déclenchement change effectivement la valeur.

**UTIL** — deux atténuverseurs (gain négatif possible), offset commutable,
mélangeur de CV à balance.

**FX** — la V4.1 annonçait un delay et un chorus ; le code était un
`fx_out = fx_in`. Il y a maintenant une vraie ligne à retard de 750 ms avec
contre-réaction et modulation du temps, plus un chorus à ligne modulée. Les
tampons sont statiques : aucune allocation dans la tâche audio.

## 3. Corrections dans l'existant

- **Repliement de spectre.** Les oscillateurs généraient une dent de scie et un
  carré naïfs. À 48 kHz, une dent de scie à 2 kHz replie de manière franchement
  audible. Ajout de **PolyBLEP** sur la dent de scie et le pulse.
- **Course de données.** `note_on()` écrivait `target_freq` et `velocity` depuis
  la tâche du séquenceur (cœur 1) pendant que la tâche audio (cœur 0) les
  lisait. Passage en `std::atomic`.
- **`rand()` dans la boucle audio.** Verrou interne et coût variable, dans le
  chemin le plus contraint du programme. Remplacé par un xorshift32.
- **Filtre.** Le SVF ne sortait qu'un passe-bas alors que la façade annonce un
  potentiomètre *Morph* et un sélecteur LP/BP/HP. Passage à une topologie qui
  expose LP, BP et HP simultanément, avec morphing continu.
- **Keytrack.** Le paramètre existait, il n'était pas lu : le filtre étouffait
  l'aigu et laissait passer tout le grave.
- **Enveloppes.** L'attaque visait exactement 1,0 en exponentielle, donc elle
  rampait indéfiniment et le temps réglé n'était jamais respecté. Elle vise
  maintenant au-delà de la cible.
- **Afficheur.** `show_bpm()` repartait d'un `clear()` global des huit digits, ce
  qui aurait éteint les LED de pas à chaque rafraîchissement. Ajout d'une ombre
  des digits : on ne réécrit que ce qui change.
- **Patchs rebouclés silencieux.** La trame de sources était remise à zéro à
  chaque échantillon, donc une source lue avant d'être calculée renvoyait 0 et
  non sa valeur précédente. Tout patch de rebouclage produisait du silence.
- **Ordre d'initialisation.** `dio::init()` était appelé après `audio::init()`,
  alors que le séquenceur lit les poussoirs dès le premier bloc.

## 3bis. Paraphonie et horloge externe

**La seconde piste du séquenceur ne jouait rien.** CV 2, Gate 2 et Accent
existaient comme sources patchables, mais aucune voix ne les recevait :
`grep` sur le moteur ne trouvait que leur écriture dans la trame. La façade
promettait deux pistes que le moteur ne pouvait pas honorer.

Le **mode paraphonique** (touche F1 de la face maître) corrige ça :

- VCO 2 quitte la hauteur commune et suit la seconde tête de lecture ;
- il reçoit sa **propre enveloppe d'amplitude**, déclenchée par Gate 2 ;
- chaque oscillateur porte son enveloppe **avant** le mélangeur ;
- le VCA commun reste ouvert tant qu'une des deux voix sonne (`max(ae, ae2)`).

Filtre, saturation et effets restent partagés. Deux lignes mélodiques
s'entendent réellement, mais elles ont la même couleur : ce n'est pas une
seconde voix complète, et ça ne prétend pas l'être.

**Bug de l'horloge externe.** Sous horloge patchée, la phase du pas restait
figée à zéro et le gate était forcé ouvert en permanence : Gate Length n'avait
aucun effet et les notes ne se redéclenchaient jamais, tout sonnait legato. La
période de l'horloge est maintenant mesurée en échantillons et sert à
reconstruire une phase, exactement comme en interne.

## 3ter. Le décodeur ignorait les quatre derniers identifiants

La boucle de `decode()` était figée à `id <= 24` alors que l'échelle est passée
à 28. **CV 2, Gate 2, Accent et Clock étaient physiquement indétectables** : un
câble venant de ces quatre sorties tombait toujours en dehors de la fenêtre du
plus proche identifiant connu, donc renvoyait `None`. Le câble se comportait
comme s'il n'était pas branché.

Cause : le générateur remplaçait la chaîne littérale `"<= 16"`. Au deuxième
passage (16 → 24, puis 24 → 28) le motif ne correspondait plus et le
remplacement échouait **silencieusement**. `gen_firmware.py` utilise maintenant
une expression régulière et **échoue bruyamment** si elle ne trouve pas la
boucle. C'est la deuxième fois qu'un remplacement littéral muet passe entre les
mailles ; toutes les substitutions critiques sont désormais assorties d'une
assertion.

## 4. Ce que le firmware ne fait toujours pas

1. **Aucune sauvegarde de preset.** La NVS n'est pas utilisée : motif, modes de
   pas et positions de potentiomètres sont perdus à l'extinction. C'est le
   prochain morceau évident.
2. **Le graphe de patch ne détecte pas les boucles.** Brancher VCF OUT sur VCF
   AUDIO IN reboucle avec un retard d'un échantillon (la trame de sources
   persiste désormais d'un échantillon à l'autre). C'est stable et musicalement
   proche d'une boucle analogique, mais rien ne limite le gain de boucle : une
   résonance forte plus un rebouclage peut saturer. Le `tanh()` de sortie
   protège les oreilles, pas la justesse.
3. **Une voix et demie.** Monophonique par défaut, paraphonique en mode F1
   (deux hauteurs, deux enveloppes d'amplitude, un seul filtre). Deux voix
   complètes coûteraient environ 1,8 fois le CPU actuel et poseraient la
   question de savoir si les potentiomètres règlent une voix ou les deux.
4. **Les affectations d'interrupteurs sont des propositions.** J'ai attribué les
   49 contacts d'après les libellés des faces avant. À confronter à l'usage réel.
5. **Rien n'a tourné sur silicium.** Tout est vérifié à la compilation
   (`-Wall -Wextra`, propre) et par audit de couverture, pas au banc.
