# LOOPER et CV I/O — conception V4.4.1

## LOOPER

La carte est autonome pour l'audio : PCM1808 → I2S local → RP2350B → I2S local → PCM5102A. Seules la commande UART et les liaisons analogiques franchissent le connecteur vers la carte principale.

### Fonctions désormais actives

- niveaux indépendants des quatre pistes ;
- gain d'entrée 0 à ×2 ;
- longueur libre terminée par un second appui sur Record ;
- longueurs synchronisées de 1 à 64 doubles-croches ;
- lecture 0,5× à 2×, inversion et demi-vitesse ;
- fondu de raccord jusqu'à 50 ms ou 10 % de la boucle ;
- Record sans doublage du signal sec ;
- Overdub qui restitue l'ancien contenu pendant la passe ;
- commande Save mise en file pour une future écriture microSD ;
- échanges entre cœurs via boîtes aux lettres et snapshots atomiques.

### Écran 3,5 pouces

Le pilote cible un ST7796S 480×320 en SPI à 40 MHz, paysage. Il dessine directement par rectangles et texte 5×7 ; aucun framebuffer de 307 200 octets n'est réservé. Le rafraîchissement est limité à 12,5 Hz sur le cœur interface. Le bus tactile I2C est réservé, mais le tactile n'est pas activé en V4.4.1.

### Mémoire

L'ancienne constante de 100 000 échantillons par piste aurait occupé 800 000 octets au total, au-delà des 520 ko internes. La V4.4.1 utilise la bibliothèque officielle `hardware_psram` du Pico SDK 2.3 avec un tampon PSRAM de 18 s par piste et un petit tampon SRAM de secours.

### Limite restante

Le programme PIO existe, mais les callbacks DMA qui relient réellement PCM1808 et PCM5102A sont encore des bouchons. Le moteur est testable sur hôte, mais la carte ne doit pas être déclarée prête à fabriquer avant un test I2S réel.

## CV I/O

Les quatre entrées physiques deviennent les sources `CvInA..D`, toutes de type **Modulation**. La quatrième entrée n'est plus présentée comme « Audio In » : le MCP3208 et le balayage MUX sont trop lents pour transporter de l'audio.

Les switches sont actifs :

- A/B/C/D uni/bi limitent chaque sortie à 0…+5 V ou autorisent −5…+5 V ;
- In A/B/C att divisent l'entrée correspondante par deux ;
- Quantize arrondit les quatre entrées au demi-ton avec l'échelle 1 V/octave.

Les valeurs de sortie partagées entre tâche audio et tâche de commandes utilisent maintenant des atomiques. Le balayage ne parcourt plus aveuglément les 256 positions MUX. Les quatre CV bruts sont lus à chaque cycle avec un filtrage plus rapide ; deux tranches de commandes sont ensuite balayées en rotation. Cela améliore nettement la réactivité des changements de pitch et des LFO externes, tout en conservant une lecture régulière de la façade. La cadence reste néanmoins une cadence de contrôle, pas une entrée audio-rate.


### Façade et séparation électrique

La tranche CV I/O occupe désormais **32 HP** et comporte 16 prises en quatre colonnes A à D :

1. `CV IN A…D` en vert : vraies entrées analogiques −5…+5 V ;
2. `IN A…D → PATCH` en jaune : sources logiques ID 33…36 représentant les tensions numérisées ;
3. `PATCH → OUT A…D` en bleu : destinations logiques qui choisissent le signal interne envoyé au DAC ;
4. `CV OUT A…D` en vert : vraies sorties analogiques −5…+5 V ou 0…+5 V.

Les prises vertes sont hors matrice 74HC595/74HCS165. Les prises jaunes et bleues ne transportent aucune tension CV : elles ne font que décrire le routage numérique. Cette séparation doit rester visible sur le PCB, le câblage et la sérigraphie.
