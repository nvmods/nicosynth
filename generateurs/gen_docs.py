# -*- coding: utf-8 -*-
"""Génère les documents tabulaires simples de la V4.4.2.

Le classeur XLSX livré est la vue mise en forme. Les CSV restent les sources
textuelles diffables et reproductibles du projet.
"""
from pathlib import Path
import csv
import gen_csv
import machine as M

ROOT = Path(__file__).resolve().parents[1]


def write_bom_csv():
    q_sources = len(M.SOURCES)
    q_dest = sum(len(t["ins"]) for t in M.TRANCHES)
    q_tranches = len(M.TRANCHES)
    rows = [
        ["Sous-système", "Référence / valeur", "Désignation", "Quantité", "Statut", "Notes"],
        ["Patch matrice", "74HC595", "Registre de sélection de sources", M.PATCH_SOURCE_BYTES, "AJOUT", "Cinq octets pour 36 sources"],
        ["Patch matrice", "2N7002", "Interrupteur open-drain de source", q_sources, "AJOUT", "Un open-drain par source"],
        ["Patch matrice", "1 kΩ 1 %", "Résistance série de source", q_sources, "AJOUT", "Une résistance série par source"],
        ["Patch matrice", "100 kΩ", "Pull-down de gate", q_sources, "AJOUT", "Un pull-down de gate par source"],
        ["Patch matrice", "74HCS165", "Registre d'entrée Schmitt", M.PATCH_DEST_BYTES, "AJOUT", "Huit octets pour 57 destinations"],
        ["Patch matrice", "4,7 kΩ 1 %", "Résistance série d'entrée", q_dest, "AJOUT", "Une résistance par destination"],
        ["Patch matrice", "82 kΩ 1 %", "Pull-up d'entrée", q_dest, "AJOUT", "Un pull-up par destination"],
        ["Patch matrice", "220 pF C0G", "Filtrage d'entrée", q_dest, "AJOUT", "Un filtrage par destination"],
        ["Patch matrice", "BAT54S", "Double diode de clamp", q_dest, "AJOUT", "Un clamp double par destination"],
        ["Backplane", "74HC595", "CS ADC + AUX", 3, "MODIFIÉ", "/OE commun GPIO8, AUX3 commande le VBUS USB"],
        ["Backplane", "100 kΩ", "Pull-down AUX au démarrage", 3, "AJOUT", "AUX maintenus bas pendant /OE"],
        ["Tranches", "CD74HC4067", "MUX de commandes", q_tranches, "MODIFIÉ", "16 voies par tranche"],
        ["Architecture", "V4.4.2", "16 tranches / matrice 36×57", 1, "MODIFIÉ", "124 commandes et 82 interrupteurs"],
        ["LOOPER", "Pimoroni PGA2350 A4", "RP2350B + 8 MB PSRAM + 16 MB flash", 1, "AJOUT", "Pico SDK 2.3+ / hardware_psram"],
        ["LOOPER", "TFT 3,5 pouces ST7796S", "Écran SPI 480×320 paysage", 1, "AJOUT", "Gabarit et perçages à vérifier"],
        ["LOOPER", "PCM1808", "ADC audio I²S", 1, "À VALIDER", "PIO/DMA non finalisé"],
        ["LOOPER", "PCM5102A", "DAC audio I²S", 1, "À VALIDER", "PIO/DMA non finalisé"],
        ["LOOPER", "Fader B10K 60 mm", "Niveaux quatre pistes", 4, "AJOUT", "Face avant 36 HP"],
        ["LOOPER", "LED bicolore", "État des quatre pistes", 4, "AJOUT", "REC/PLAY"],
        ["LOOPER", "MicroSD + support", "Sauvegarde des boucles", 1, "OPTION", "Pilote non développé"],
        ["LOOPER", "PCB carte LOOPER", "PGA2350 + audio + TFT", 1, "À CONCEVOIR", "Schéma KiCad final absent"],
        ["CV I/O", "MCP4822", "DAC double 12 bits", 2, "AJOUT", "Quatre sorties CV"],
        ["CV I/O", "AOP quadruple ±12 V", "Conditionnement 4 IN / 4 OUT", 2, "À VALIDER", "Référence et valeurs à simuler"],
        ["CV I/O", "Réseaux résistifs 0,1 %", "Gain / offset / atténuation", 1, "À DIMENSIONNER", "Schéma analogique requis"],
        ["CV I/O", "BAT54S / clamps", "Protection huit voies", 8, "À VALIDER", "Essais erreur ±12 V"],
        ["CV I/O", "Jack 3,5 mm mono", "4 CV IN + 4 CV OUT réels", 8, "AJOUT", "Hors matrice ; face CV I/O 32 HP"],
        ["CV I/O", "Jacks de patch logique", "4 sources + 4 destinations", 8, "INCLUS", "Déjà comptés dans les 93 jacks de matrice"],
        ["CV I/O", "PCB carte CV I/O", "Carte analogique ±12 V / 3,3 V", 1, "À CONCEVOIR", "Schéma KiCad final absent"],
        ["SUPPRIMÉ", "R-ID / pull-down ADC", "Identification résistive", 32, "SUPPRIMÉ", "Archivé V4.2"],
    ]
    out = ROOT / "bom" / "BOM_v4_4_1_looper_tft.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as handle:
        csv.writer(handle, delimiter=";").writerows(rows)


def main():
    M.check()
    gen_csv.main()
    write_bom_csv()
    print("Documentation tabulaire V4.4.2 régénérée")


if __name__ == "__main__":
    main()
