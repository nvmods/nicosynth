# -*- coding: utf-8 -*-
"""Génère les tables CSV V4.4.2 depuis machine.py."""
from pathlib import Path
import csv
import machine as M

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "csv"
OUT.mkdir(exist_ok=True)


def write(name, header, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(header)
        w.writerows(rows)


def main():
    M.check()
    owners = {sid: t for t in M.TRANCHES for sid in t["outs"]}
    write("source_ids.csv",
          ["Source", "Enum firmware", "Tranche", "Jack", "Type", "74HC595", "Bit", "Étage"],
          [[sid, enum, owners[sid]["name"], label, typ,
            "SRC%d" % ((sid - 1) // 8), (sid - 1) % 8,
            "74HC595 -> 2N7002 open-drain -> 1 kΩ -> TIP"]
           for sid, enum, label, typ in M.SOURCES])

    dst_rows = []
    idx = 0
    for t in M.TRANCHES:
        for label, dest, accepted in t["ins"]:
            r, b = divmod(idx, 8)
            dst_rows.append([idx + 1, dest, t["name"], label, accepted,
                             "DST%d" % r, b, "D%d" % b,
                             "TIP -> 4,7 kΩ -> logique; 82 kΩ pull-up; 220 pF; BAT54S"])
            idx += 1
    write("patch_destinations.csv",
          ["Destination", "Enum firmware", "Tranche", "Jack", "Type accepté",
           "74HCS165", "Bit logique", "Entrée physique", "Étage"], dst_rows)

    control_rows = []
    for ti, t in enumerate(M.TRANCHES):
        for ch, (label, param) in enumerate(M.controls(t)):
            control_rows.append([ti, t["key"], t["name"], ch, label, param])
    write("controls.csv", ["Index tranche", "Clé", "Tranche", "Canal logique", "Commande", "Paramètre"], control_rows)

    switch_rows = []
    for ti, t in enumerate(M.TRANCHES):
        for bit, label in enumerate(t["switches"]):
            switch_rows.append([ti, t["key"], t["name"], bit, label, "actif bas"])
    write("switches.csv", ["Index tranche", "Clé", "Tranche", "Bit 74HC165", "Interrupteur", "Polarité"], switch_rows)

    matrix_rows = []
    for sid, enum, label, typ in M.SOURCES:
        matrix_rows.append(["SOURCE", sid, enum, owners[sid]["name"], label, typ,
                            "74HC595 SRC%d Q%d" % ((sid - 1) // 8, (sid - 1) % 8),
                            "Gate 2N7002", "TIP via 1 kΩ"])
    for row in dst_rows:
        matrix_rows.append(["DESTINATION", row[0], row[1], row[2], row[3], row[4],
                            "%s %s" % (row[5], row[7]), "nœud logique", "TIP via 4,7 kΩ"])
    write("patch_matrix_wiring.csv",
          ["Rôle", "N°", "Enum", "Tranche", "Jack", "Type", "Registre", "Nœud", "Connexion jack"], matrix_rows)

    idc = [
        [1, "+5V"], [2, "DGND"], [3, "+5V"], [4, "DGND"],
        [5, "SPI_SCLK ADC"], [6, "DGND"], [7, "SPI_MOSI ADC"], [8, "DGND"],
        [9, "SPI_MISO ADC"], [10, "DGND"], [11, "ADC_CS_N"], [12, "DGND"],
        [13, "MUX_S0"], [14, "MUX_S1"], [15, "MUX_S2"], [16, "MUX_S3"],
        [17, "DGND"], [18, "RÉSERVE"], [19, "IO_SHIFT_CLK"], [20, "SHIFT_PL_N"],
        [21, "IN165_SER_IN"], [22, "IN165_QH_OUT"], [23, "DGND"], [24, "RÉSERVE"],
        [25, "SHIFT_LATCH"], [26, "OUT595_SER_IN"], [27, "OUT595_QH_OUT"], [28, "DGND"],
        [29, "+3V3_DIGI"], [30, "DGND"], [31, "+3V3_ANALOG"], [32, "AGND"],
        [33, "+3V3_ANALOG"], [34, "AGND"],
    ]
    write("connecteur_IDC_2x17.csv", ["Broche", "Signal V4.5-RC1"], idc)

    patch_conn = [
        [1, "+3V3_DIGI"], [2, "PATCH_GND"], [3, "IO_SHIFT_CLK"], [4, "SHIFT_LATCH"],
        [5, "SHIFT_PL_N"], [6, "PATCH595_SER_IN"], [7, "PATCH595_QH_OUT"],
        [8, "PATCH165_QH_OUT"], [9, "PATCH_OE_N"], [10, "PATCH_GND"],
        [11, "+3V3_DIGI"], [12, "USB_OC_N"],
    ]
    write("connecteur_patch_matrice_1x12.csv", ["Broche", "Signal"], patch_conn)

    cvio = next(t for t in M.TRANCHES if t["key"] == "CVIO")
    physical = []
    front = []
    for index, channel in enumerate(cvio["physical_cv_inputs"]):
        physical.append([channel, "CV IN", "PRISE RÉELLE", "-5..+5 V", "AOP/protection -> MCP3208 CH%d (direct)" % (index+1), "hors matrice"])
        front.append([channel, 1, "CV IN %s" % channel, "cv_physical_in", "tension -5..+5 V", "CvInRaw%s" % channel])
        sid, enum, _, typ = M.SOURCES[32 + index]
        front.append([channel, 2, "IN %s -> PATCH" % channel, "source logique", "ID %d / %s" % (sid, typ), enum])
        label, dest, accepted = cvio["ins"][index]
        front.append([channel, 3, "PATCH -> OUT %s" % channel, "destination logique", accepted, dest])
        front.append([channel, 4, "CV OUT %s" % channel, "cv_physical_out", "-5..+5 V ou 0..+5 V", "MCP4822/AOP"])
    for channel in cvio["physical_cv_outputs"]:
        physical.append([channel, "CV OUT", "PRISE RÉELLE", "-5..+5 V ou 0..+5 V", "MCP4822 -> AOP/protection", "hors matrice"])
    write("cvio_conditioning.csv",
          ["Canal", "Fonction", "Nature", "Plage", "Chaîne", "Matrice"], physical)
    write("cvio_front_ports.csv",
          ["Canal", "Ordre vertical", "Libellé façade", "Type de prise", "Signal", "Enum/paramètre"], front)

    print("CSV V4.4.2 générés :", len(M.SOURCES), "sources,", len(dst_rows), "destinations")

if __name__ == "__main__":
    main()
