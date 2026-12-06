# PATCHCORE RC4.2 — jeu au clavier MIDI

1. Extraire entièrement le ZIP. Brancher le clavier USB au PC.
2. Dans `jumeau_numerique`, lancer `LANCER_JUMEAU_WINDOWS.bat` (Python 3 requis). Sous Linux : `sh lancer_jumeau_linux.sh`.
3. Ouvrir l'adresse locale affichée dans Chrome ou Edge. Cliquer **CONNECTER MIDI**, autoriser l'accès et sélectionner le clavier si nécessaire.
4. Charger **Clavier · basse ronde**, jouer, ajuster les paramètres et expérimenter les patchs. Les deux autres presets clavier sont lead vintage et texture évolutive mono.
5. Tester le profil RC4 hauteur/gate puis le profil Prototype expressif. Le second ajoute des capacités qui restent à intégrer à l'ESP32. Le DSP RC4 est sélectionné par défaut.
6. Enregistrer un WAV ou exporter un patch si un son est intéressant.

Sans clavier MIDI, utiliser les touches virtuelles à l'écran ou activer les touches PC. Plus d'informations dans `jumeau_numerique/README.md`.

Tests hôte : 10 tests MIDI/DSP, test DSP historique, 9 comparaisons du DSP C++ et JavaScript, 2052 combinaisons de patch. Le navigateur a été bloqué par la politique de navigation de l'environnement ; l'accès au clavier physique n'a pas été testé. Aucun PCB ni firmware embarqué n'a été modifié. Les fonctions analogiques et le looper non qualifiés restent hors prédiction.
