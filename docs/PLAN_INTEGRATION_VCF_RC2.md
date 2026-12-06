# Banc VCF SSI2164 RC2 (non libéré)

- J1 : 1 +12VA, 2 GND, 3 -12VA. Alimentations limitées en courant, vérifier polarité avant mise sous tension.
- J2 : 1 +3V3, 2 GND, 3 SCLK, 4 MOSI, 5 CS_N, 6 SEL0, 7 SEL1, 8 GND. MCU 3,3 V externe; masses communes. Les deux rails analogiques et le 3,3 V doivent être présents.
- J3 : 1 SEND, 2 GND, 3 RETURN, 4 GND. Mono ligne; générateur 100 mV RMS au début, augmenter progressivement, entrée de mesure haute impédance. Pas de CV Eurorack directe, pas de branchement sous tension ou avec un rail absent.
- J4 : 1 HP, 2 UBP, 3 LBP, 4 LP, 5 GND. Points de mesure haute impédance.

DG409 : SEL1:SEL0 = 00 bypass, 01 LP, 10 BP, 11 HP. Bypass par multiplexeur, non garanti hors tension. MCP4822 gain 1x, LDAC à GND : mot A 0x3000|code cutoff, mot B 0xB000|code Q, CS par mot de 16 bits, MSB first. Tension nominale 0,5 mV/LSB. Limiter initialement cutoff à 0–2 V et Q à 0–1,75 V ; démarrer en résonance basse après vérification de la réponse réelle (la tension Q est un paramètre de gain et non une valeur de facteur Q). Le cutoff nominal décroît approximativement de trois décades sur 2 V; calibrer par balayage, ne pas garantir la réponse avant mesure.

Recette : inspecter les rails, mesurer courant et offsets en bypass, contrôler les trois intégrateurs au scope, relever les réponses LP/BP/HP en fréquence, vérifier la stabilité et la compensation aux extrêmes, puis qualifier niveau, bruit, saturation et commutation. Ajuster Cx et seuil Zener par mesure. Confirmer empreintes et disposition sur PCB.

Insertion DSP : requiert une voie DAC SEND mono et une voie ADC RETURN synchrone, séparées de la sortie stéréo finale. Fixer horloges, budget GPIO, adaptation niveau/anti-aliasing, latence, ordre du graphe DSP et feedback. Cette interface n'est pas implémentée en RC2. Aucun changement de comportement du VCF logiciel.
