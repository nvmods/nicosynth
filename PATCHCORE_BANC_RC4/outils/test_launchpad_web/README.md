# Banc de test Web MIDI Launchpad

Ce banc permet de valider le câble, le nom USB-MIDI, la grille X-Y et les LED avant de fabriquer la carte maître.

Sous Windows, lancer `LANCER_TEST_WINDOWS.bat`, puis utiliser Chrome ou Edge et cliquer sur **Connecter**. Sous Linux, lancer `./lancer_test_linux.sh` et ouvrir `http://localhost:8766`.

Le test n'écrit rien dans le Launchpad : il utilise uniquement les messages MIDI Legacy volatils.
