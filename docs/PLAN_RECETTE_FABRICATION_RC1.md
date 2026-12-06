# Recette matérielle — ordre des validations

Le prototype est à réaliser avec modules sélectionnés et une alimentation de laboratoire SELV limitée en courant. Ne pas connecter de matériel Eurorack à la matrice logique, ni de CV réel externe avant tests. Ne pas mettre sous tension l'ancien SSI2164. Aucun Gerber ni PCB routé n'est fourni.

| Étape | Banc | Critère de passage | État RC1 |
|---|---|---|---|
| 0 | KiCad 9 : import des 9 schémas, contrôle ERC, rapport des empreintes | zéro erreur inexpliquée ; brochage/pas fabricant contrôlés | NON FAIT |
| 1 | Alimentation à vide puis sous charges simulées | 5 V et 3,3 V stables ; ±12 V corrects ; pas de retour de courant, thermique acceptable ; courant maximal consigné | NON FAIT |
| 2 | ESP32 seul + 595/165, contrôle BOOT/RESET/UART0 | aucun /CS actif pendant reset ; aucune alimentation USB avant enable ; /OE correct | NON FAIT |
| 3 | 1 tranche + 1 source + 2 destinations | pas d'erreur lecture, aucune collision SPI, taux de scan et latence mesurés | NON FAIT |
| 4 | Matrice 8 destinations / source, variation température, test de résistance et ESD | VIL/VIH garanti avec tolérances ; pas de routage fantôme. Test ±12V seulement sur montage de protection séparé limité en courant | NON FAIT |
| 5 | CV I/O isolé ; sources de précision, voltmètre, charge résistive puis capacitive | zéro stable, erreur gain/offset mesurée, 3 points et 2 températures ; pas d'oscillation ; démarrage et extinction sans signal dangereux | NON FAIT |
| 6 | Looper : build Pico SDK cible ; générateur audio, oscilloscope et analyseur logique | 12,288 / 3,072 / 0,048 MHz ; I²S aligné ; aucun défaut FIFO sur 60 min ; latence mesurée ; enregistrement/lecture réels | NON FAIT |
| 7 | Sorties ligne et ampli casque, charge artificielle | amplitude, offset DC, clipping, bruit ; aucune sortie bridgée partagée à la masse | NON FAIT |
| 8 | 16 tranches, écran, USB Launchpad, CV et looper ; charge maximale | aucun reset, erreur, surchauffe, défaut de scan, audio interrompu | NON FAIT |
| 9 | Filtre analogique séparé puis insertion | réponse fréquentielle, stabilité, commutation, latence DSP, marges de tension ; nouveau circuit | NON FAIT |
| 10 | Routage, DRC, contrôle mécanique sur pièces achetées, BOM fabricant | DRC/ERC sans défaut inexpliqué ; PDF pinout validé ; 1er exemplaire testé ; version libérée | NON FAIT |

## Contrôle local automatisé

Sous Windows : `generateurs\GENERER_V4_5_RC1_WINDOWS.bat` (Python 3). Pour les tests hôtes C++, WSL/Linux avec Python 3, g++ et Bash : `bash generateurs/generer_v4_5_rc1.sh`. Exécuter `python generateurs/preflight_fabrication.py` avec KiCad 9 dans le PATH pour obtenir les ERC natifs. Le préflight reste en échec tant que la validation physique n'est pas documentée.

Ne pas confondre succès du validateur de format, tests logiciels hôtes, simulation électrique, ERC, DRC et validation sur matériel. Seules les deux premières catégories sont réalisées dans cette livraison.
