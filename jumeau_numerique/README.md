# NicoSynth — jumeau numérique RC4.2 MIDI · presets électro vintage

**Banc logiciel indépendant.** Le DSP est issu de PatchCore RC4, pas un modèle analogique validé des cartes Eurorack R02. Version restaurée depuis le dépôt archivé du 13 décembre 2026 ; les PCB et firmwares ne sont pas modifiés.

## Démarrage
Windows : `LANCER_JUMEAU_WINDOWS.bat` ; Linux : `sh lancer_jumeau_linux.sh`. Le serveur local ouvre le navigateur et affiche son adresse (127.0.0.1:8765 par défaut). Utiliser Chrome ou Edge pour Web MIDI. Python 3 et un navigateur moderne avec AudioWorklet. Démarrer l'audio. Fréquence demandée 48 kHz ; si non disponible, l'application ne substitue pas silencieusement une autre fréquence. Les presets sont des exemples de réglages à reproduire sur les commandes physiques, pas une fonction de rappel du matériel.

Le mode **RC4 physique — DSP actuel** est sélectionné au démarrage et après import. Le mode expérimental peut être choisi explicitement mais n'est pas une prédiction du son matériel. Les commandes estompées sont inactives dans le modèle choisi. Le contact VCO1 Ring agit en hard sync (libellé matériel conservé). La position 3 poles ne sélectionne aucun filtre supplémentaire en RC4 ; l'ancien mode expérimental 24 dB est un SVF cascadé, pas le SSI2164.

Les quatre réglages CV virtuels simulent une tension externe ±5 V, convertie en code ADC selon le conditionnement RC4. Les afficheurs de sortie indiquent des valeurs DAC nominales, pas des mesures. Les commandes du looper sont simulées, mais ni son tampon audio ni son état matériel ne sont émulés. Aucun retour UART fictif. Le filtre SSI2164 séparé n'est pas raccordé au DSP dans le firmware actuel.

## Tests
Dans `jumeau_numerique`, `node test_dsp_node.js` valide la stabilité du DSP. Depuis le projet complet, `node jumeau_numerique/tests_host/check_contract.js` vérifie les tables de patch et la correspondance des commandes. `node jumeau_numerique/tests_host/compare.js` compile le véritable code C++ RC4 via g++ (C++20, bash) avec uniquement I/O et RTOS simulés, puis compare les rendus PCM sur neuf scénarios (dont deux avec clavier). Le script optionnel `tests_host/smoke_browser.py` nécessite Playwright et Chromium ; son exécution a été bloquée par la politique de navigation de l'environnement de travail. Les tests Node n'attestent pas le rendu audio dans un navigateur réel. Le projet historique complet, avec le firmware C++ et les CSV nécessaires à ces deux tests, est conservé dans la [branche archive](https://github.com/nvmods/nicosynth/tree/archive/pre-nettoyage-2026-12-13). Pour exécuter ces tests, copier ce dossier `jumeau_numerique` dans une copie de travail séparée de cette archive. Ne pas réintégrer les fichiers historiques dans le catalogue actif.


## Clavier MIDI (RC4.2)
1. Brancher le Swissonic EasyKey 49 (ou autre clavier USB-MIDI) au PC par USB. Aucune interface audio MIDI DIN n'est nécessaire pour le jumeau. Fermer les logiciels qui monopolisent le périphérique.
2. Lancer l'application via le script local ; utiliser Chrome/Edge à l'adresse affichée dans le terminal (ne pas ouvrir index.html en file://).
3. Baisser le volume des enceintes, cliquer CONNECTER MIDI, autoriser l'accès MIDI si demandé. Un périphérique unique est sélectionné automatiquement ; sinon sélectionner l'entrée du clavier dans la liste. Choisir le canal ou Tous (Omni). L'audio est démarré et la source bascule vers Clavier, séquenceur arrêté.
4. Charger un preset « Clavier · basse ronde », « Clavier · lead vintage » ou « Clavier · texture évolutive (mono) ». Jouer quelques notes, modifier le cutoff et la résonance, les enveloppes, les oscillateurs et poser des câbles virtuels. Le panneau affiche les notes, la fréquence de base, la vélocité reçue et les touches maintenues. La fréquence finale des VCO dépend des modulations et du glide.
5. En mode RC4 hauteur/gate, la note la plus récente commande les deux oscillateurs (si PARA désactivé). Relâcher la dernière note reprend une note maintenue, sinon ferme le gate et laisse le release. Une note liée ne force pas de redéclenchement. Les vélocités reçues sont affichées mais le moteur RC4 utilise encore la vélocité du séquenceur. Le pilote de clavier générique et la pile de notes restent à porter dans le firmware ESP32.
6. Le profil Prototype expressif est indépendant du sélecteur DSP et ajoute la vélocité au VCA/VCF selon leurs potars, la molette de pitch ±2 demi-tons, CC1 = vibrato LFO1 jusqu'à ±1 demi-ton, CC64 = sustain. Ces fonctions supplémentaires ne sont PAS validées sur le matériel RC4. L'aftertouch n'est pas utilisé. Le clavier reste monophonique avec deux VCO, sans polyphonie d'accords. Le profil RC4 et le DSP strict sont les choix par défaut.
7. RUN réactive le séquenceur sans donner la priorité de hauteur/gate au séquenceur ; les rythmes doivent être configurés et partagent la chaîne audio/VCF/VCA. PARA permet au VCO2 de suivre le séquenceur, pas une deuxième note du clavier. Pour revenir au fonctionnement séquenceur seul, choisir Séquenceur RC4 et RUN.
8. Pour tester sans clavier, cliquer ou toucher les 49 touches virtuelles (Do2 à Do6), ou cocher « Activer touches PC » : rangée physique QWERTY Q W E R T Y U I O P (AZERTY A Z E R T Y U I O P), touches numériques 2/3/5/6/7/9/0 pour les dièses, choix de l'octave. Le clavier PC est désactivé par défaut pour ne pas gêner la manipulation des commandes du rack. Le clavier virtuel sélectionne automatiquement le mode clavier. PANIC libère les notes (le release et les effets peuvent encore résonner). En cas de perte de focus, de déconnexion MIDI ou de changement de canal/profil, les notes sont libérées.
9. Utiliser ENREGISTRER WAV pour capturer le master et EXPORTER LE PATCH pour sauvegarder les réglages/connexions. Ces fichiers restent locaux. L'enregistrement ne sauvegarde pas les événements MIDI et le patch ne sauvegarde pas les notes maintenues.

## Tests spécifiques RC4.2
`node tests_host/keyboard.js` : décodage MIDI, canaux, legato, sustain, pitch, modulation, relâchement, égalité PCM avec le chemin manuel du jumeau et retour au séquenceur. Les neuf comparaisons C++ nécessitent le projet complet RC4.1 (copier le dossier jumeau_numerique dans le projet à la place de l'ancien). Le test navigateur optionnel nécessite un environnement autorisant l'accès localhost. Pas de test USB physique dans cet environnement.

Le Launchpad n'est pas piloté par cette mise à jour. Aucun changement de PCB ni de firmware embarqué. Filtre analogique SSI2164 et audio du looper toujours non simulés ; les limites de l'audit RC4.1 s'appliquent.


## Presets électro vintage — analyse de timbre (18 décembre 2026)

Ces deux patches originaux prennent pour point de départ des mesures d'un extrait
officiel du mix studio de *Four To The Floor* (Ofenbach & Starsailor). L'audio source
n'est pas distribué dans ce dépôt. Il n'y a pas de notes, de mélodie, de sample ni
de reproduction du morceau. L'identification des instruments exacts et leurs
réglages n'ont pas été confirmés ; le mix n'est pas une piste de synthé isolée.

Dans la liste des patches, charger **Clavier · électro vintage — basse mono**
ou **Clavier · électro vintage — chorus stéréo (exp.)**. Le chargement sélectionne
explicitement le modèle correspondant, active la source Clavier et arrête le
séquenceur. Choisir le profil Prototype expressif pour la molette, la modulation,
la vélocité et le sustain. Ce profil n'est pas qualifié sur le matériel RC4.

| Élément | Basse mono RC4 | Chorus stéréo (exp.) |
|---|---|---|
| VCO 1 | Dent de scie +1 octave | Idem |
| VCO 2 | Carré 50 %, hauteur de la touche | Idem |
| MIX VCO 1 / 2 | 62 % / 31 % (gain avant filtre) | Idem |
| Cutoff nominal (sans modulation) | ~489 Hz | ~642 Hz |
| Résonance | 18 % (normalisée) | Idem |
| VCF | SVF numérique 12 dB/oct. | SVF cascadé 24 dB/oct. |
| VCA A/D/S/R | constantes ~10 ms / 249 ms / 82 % / 160 ms | Idem |
| Delay | Désactivé | Désactivé |
| Chorus | Désactivé | Stéréo, 0,65 Hz ; profondeur 50 % |
| Chorus HP (exp.) | Inactif | Départ humide passe-haut, deux étages à 180 Hz ; sec centré |

Les constantes de temps ADSR ne sont pas des durées totales jusqu'à la fin des
phases (les courbes sont exponentielles). En jouant La1, les VCO sont à 110 et
55 Hz. Le switch FX **Chorus HP (exp.)** est purement logiciel ; il ne modifie
pas le PCM strict. Le filtre numérique et le chorus ne sont ni un modèle SPICE
de notre Diode Ladder, ni un modèle exact Roland. Le preset ne simule pas la
polyphonie d'un JUNO. Les imports de patch gardent par sécurité le DSP strict ;
recharger le preset ou sélectionner le modèle expérimental après un import
pour retrouver la variante stéréo.

### Contrôles effectués

```bash
node test_dsp_node.js
node tests_host/keyboard.js
node tests_host/electro_vintage.js
```

Le test des nouveaux presets lit directement les réglages de l'interface et
rend le signal avec le vrai worklet. Sur La1, après stabilisation :

| Mesure | Cible indicative (mix studio) | Basse mono | Chorus stéréo |
|---|---:|---:|---:|
| Octave 110 Hz relative à 55 Hz | +0,1 dB | −0,6 dB | −0,2 dB |
| Harmonique 165 Hz | −12,4 dB | −13,2 dB | −13,6 dB |
| Harmonique 275 Hz | −18,9 dB | −18,4 dB | −19,5 dB |

Dans la variante stéréo, le rapport latéral/central mesuré autour de la
fondamentale (48–62 Hz, incluant les bandes latérales du chorus) est −39,1 dB.
Le passe-haut réduit ce latéral d'environ 21 dB comparé au même patch sans
passe-haut. Les autres harmoniques et les effets du mix ne sont pas identiques.
Les tests vérifient également le relâchement, les deux fréquences, la marge
avant saturation, la différence gauche/droite et l'absence d'effet de l'option
passe-haut en RC4 strict.

Le test de contrat, exécuté avec les références archivées, passe (36 sources,
57 destinations, 124 commandes ADC, 82 contacts, 2052 combinaisons). Les
10 tests MIDI et le test DSP historique passent. Le test Chromium local n'a
pas pu démarrer : exécutable Chromium absent derrière le script système.
L'audio temps réel du navigateur et l'USB-MIDI physique restent à valider sur
le PC utilisateur. Aucun PCB n'est qualifié par ces tests.


## Module Performance R01 (candidat)
Le panneau **NicoSynth Performance** ajoute les modes Gamme, Arpège, Accord arpégé, Riff, Séquence et Random, tempo/swing/gate, transposition par une touche, HOLD, 4 presets locaux et export/import JSON. En Direct, le MIDI RC4.2 reste inchangé. Pour tester, charger un timbre clavier puis sélectionner Riff et appuyer sur JOUER DO; STOP/PANIC libère les notes. Les quatre contrôles CV sont des afficheurs virtuels 0–5 V non patchés dans RC4. La surface Launchpad Legacy est optionnelle et non testée sur matériel. Le navigateur doit rester visible pour le timing.

Voir le [module matériel et firmware](../eurorack/R02/modules/NS_PERFORMANCE/README.md), les limites et [tests](../eurorack/R02/modules/NS_PERFORMANCE/VALIDATION.md). Le nouveau test browser `tests_host/smoke_performance.py` est à exécuter sur un poste avec Chromium/Playwright ; le navigateur n'était pas disponible sur le banc. Le DSP RC4 et les presets timbre d'origine ne sont pas modifiés.
