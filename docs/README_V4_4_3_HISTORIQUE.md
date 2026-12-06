# Synthé modulaire numérique — V4.4.1 LOOPER TFT + CV I/O

Cette révision intègre les deux nouvelles tranches :

- **LOOPER quatre pistes** sur carte RP2350B/PGA2350 avec PSRAM, ADC/DAC I2S locaux et écran TFT SPI 3,5 pouces ;
- **CV I/O 32 HP** avec quatre entrées et quatre sorties physiques ±5 V, plus huit prises de patch logique clairement séparées.

La matrice logique comporte maintenant **36 sources**, **57 destinations**, 16 tranches, 126 commandes analogiques et 82 interrupteurs. Les câbles de façade continuent uniquement à décrire le graphe de routage ; ils ne transportent pas le signal audio/CV interne. La tranche CV I/O possède **16 prises** : huit prises vertes transportent les vraies tensions ±5 V et restent hors matrice ; quatre prises jaunes exposent CV In A…D comme sources logiques et quatre prises bleues choisissent ce qui alimente CV Out A…D. Les huit prises jaunes/bleues ne transportent aucun CV analogique.

## Écran du looper

La face LOOPER passe à **36 HP**. Le gabarit prévoit un module ST7796S 480×320 en paysage : contour de module 92,44×61 mm et fenêtre visible 74,5×50 mm. Le contour doit être comparé au module réellement acheté avant usinage.

L'affichage montre l'état des quatre pistes, leur niveau, la progression, la durée, le mode Sync/Free, Forward/Reverse et la vitesse. Le pilote redessine seulement les zones dynamiques, sans framebuffer complet.

## Mémoire du looper

La cible recommandée est un **Pimoroni PGA2350** avec 8 Mio de PSRAM. Avec Pico SDK 2.3 ou ultérieur et `hardware_psram`, le tampon est dimensionné à 18 s par piste. Un repli à 0,83 s par piste utilise 320 ko de SRAM interne si la PSRAM est absente.

## Façade CV I/O

La façade a été élargie de 20 à **32 HP** pour éviter toute confusion dangereuse entre les prises réelles et les prises de routage. Vert = tension réelle ; jaune/bleu = patch logique. La BOM compte donc 93 jacks de matrice plus 8 jacks CV physiques.

## Réactivité CV I/O

Les quatre entrées CV sont échantillonnées à haute priorité à chaque cycle. Deux tranches de potentiomètres sont balayées en rotation, ce qui évite qu'un balayage complet de 256 positions ralentisse les notes et les modulations externes.

## Validation

```bash
./tests/build_and_run.sh
python3 generateurs/audit.py
```

Le rapport détaillé est dans `docs/AUDIT_V4_4_1.md`. Il distingue les contrôles logiciels réussis des validations physiques encore nécessaires.

## Points bloquants avant PCB

1. Les callbacks PIO/DMA I2S PCM1808/PCM5102A de la carte looper restent à finaliser et tester sur cible.
2. Les schémas KiCad dédiés LOOPER et CV I/O doivent être générés/complétés après installation de `kiutils==1.4.8`.
3. Le gabarit mécanique TFT et l'étage analogique ±5 V doivent être validés sur les références réellement achetées.

Le futur clavier MIDI n'est pas inclus : GPIO42 est désormais utilisé par le lien UART vers le looper.

## Correctif KiCad 9 — V4.4.3

Les sept schémas ont été réémis avec des identifiants d’unités valides :
`Nom_0_1` pour le corps et `Nom_1_1` pour les broches. L’ancienne forme
`Nom_0_1_0_1` était produite parce que le suffixe unité/style était ajouté
deux fois.

Le générateur transmet désormais uniquement `entryName=name` à KiUtils et
`validate_kicad.py` contrôle automatiquement les noms d’unités, les `lib_id`,
les UUID, les instances et l’équilibrage des S-expressions.

Sous Windows, relancer :

```bat
generateurs\GENERER_V4_4_3_WINDOWS.bat
```
