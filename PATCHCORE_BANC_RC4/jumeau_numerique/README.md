# Jumeau numérique V4.4.2

Le rack représente désormais les tranches **LOOPER** et **CV I/O**. Les quatre
entrées CV virtuelles peuvent moduler le moteur grâce aux sources 33 à 36 et
la matrice utilise les 57 destinations de la V4.4.2.

Le LOOPER affiche sa nouvelle interface 3,5 pouces et accepte les câbles de
commande, mais son tampon audio RP2350/PSRAM n’est pas émulé dans
l’AudioWorklet. L’évaluation précise du son du looper repose donc sur les tests
C++ du moteur et, ensuite, sur le prototype PCM1808/PCM5102A.
