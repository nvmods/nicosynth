# -*- coding: utf-8 -*-
"""Audit V4.4.3 : matrice, Launchpad, LOOPER RP2350/TFT et CV I/O.

Les erreurs de cohérence font échouer le script. Les avertissements et les
bloquants matériels sont rapportés séparément afin de distinguer un projet
logiciellement cohérent d'un projet immédiatement fabricable.
"""
from __future__ import annotations

from pathlib import Path
import csv
import py_compile
import re
import subprocess
import sys

import machine as M

ROOT = Path(__file__).resolve().parents[1]
FW = ROOT / "firmware" / "main"
LOOP = ROOT / "looper_rp2350"
PASS: list[str] = []
FAIL: list[str] = []
WARN: list[str] = []
BLOCK: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    if condition:
        PASS.append(label)
    else:
        FAIL.append(label + (f" — {detail}" if detail else ""))


def warn(condition: bool, label: str) -> None:
    if condition:
        WARN.append(label)


def blocker(condition: bool, label: str) -> None:
    if condition:
        BLOCK.append(label)


def count_csv(path: Path) -> int:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return sum(1 for _ in csv.reader(handle, delimiter=";")) - 1


# ---------------------------------------------------------------- canonique
stats = M.check()
expected = {
    "tranches": 16,
    "sources": 36,
    "destinations": 57,
    "controls": 124,
    "switches": 82,
    "source_bytes": 5,
    "dest_bytes": 8,
}
for key, value in expected.items():
    check(stats[key] == value, f"définition canonique : {key} = {value}", str(stats[key]))
check(len(M.PARAMS) == len(set(M.PARAMS)), "aucun Param dupliqué")
physical_bindings = [param for tranche in M.TRANCHES for _, param in M.controls(tranche)]
check(len(physical_bindings) == len(set(physical_bindings)),
      "aucun paramètre commandé par deux organes physiques")
check("MixVco1Level" in M.PARAMS and "MixVco2Level" in M.PARAMS
      and not any(label == "Level" for tranche in M.TRANCHES[:2]
                  for label, _ in M.controls(tranche)),
      "niveaux VCO présents uniquement sur la tranche MIX")
loop_spec = next(t for t in M.TRANCHES if t["key"] == "LOOP")
cvio_spec = next(t for t in M.TRANCHES if t["key"] == "CVIO")
check(loop_spec["hp"] == 36 and "TFT 3,5" in loop_spec["sub"],
      "LOOPER 36 HP avec TFT 3,5 pouces")
check(len(M.controls(loop_spec)) == 8 and len(loop_spec["switches"]) == 8,
      "LOOPER : 8 commandes analogiques et 8 interrupteurs")
check(len(M.controls(cvio_spec)) == 12 and len(cvio_spec["switches"]) == 8,
      "CV I/O : 12 lectures analogiques et 8 interrupteurs")
check(cvio_spec["hp"] == 32 and len(cvio_spec.get("physical_cv_inputs", [])) == 4
      and len(cvio_spec.get("physical_cv_outputs", [])) == 4,
      "CV I/O 32 HP : 8 prises CV réelles déclarées hors matrice")
check(M.SOURCES[35][2:] == ("CV In D", "Modulation"),
      "source 36 = CV In D de type Modulation", str(M.SOURCES[35]))

# ---------------------------------------------------------------- firmware ESP
cfg = (FW / "config.h").read_text(encoding="utf-8")
audio = (FW / "audio.cpp").read_text(encoding="utf-8")
control = (FW / "control_bus.cpp").read_text(encoding="utf-8")
ptypes = (FW / "patch_types.cpp").read_text(encoding="utf-8")
cmake_esp = (FW / "CMakeLists.txt").read_text(encoding="utf-8")
check(re.search(r"kNumTranches\s*=\s*16", cfg) is not None, "firmware : 16 tranches")
check("kPatchSources       = 36" in cfg and "kPatchDestinations  = 57" in cfg,
      "firmware : matrice 36 × 57")
check("LOOPER_UART_TX = GPIO_NUM_42" in cfg and "GPIO42 reste libre" not in cfg,
      "GPIO42 réellement affecté au LOOPER")
check(all(name in cmake_esp for name in ("looper_link.cpp", "cvio.cpp")) and (FW / "cvio_math.h").exists(),
      "sources LOOPER/CV I/O intégrées au composant ESP-IDF")
check("std::atomic<float> cv_out_pending[4]" in audio,
      "sorties CV protégées entre tâches par atomiques")
check(all(token in audio for token in ("cvio_math::input", "cvio_math::output", "CvInRawD")),
      "mise à l'échelle et quantification CV consommées dans le moteur")
check(all(token in control for token in ("LoopLevel1", "LoopSpeed", "set_controls", "Command::Save")),
      "commandes physiques LOOPER envoyées au RP2350")
check("scan_cvio_inputs_fast" in control and "kPanelTranchesPerCycle = 2" in control,
      "entrées CV prioritaires et façade balayée par tranches")
check("case SourceId::CvInD" in ptypes and "AcceptedType::Modulation" in ptypes,
      "CV In D n'est plus déclaré comme audio")


# Ressources de broches et tailles d'énumérations
pins = re.findall(r"constexpr gpio_num_t (\w+)\s*=\s*GPIO_NUM_(\d+);", cfg)
used_gpio = [int(value) for _, value in pins]
check(len(used_gpio) == len(set(used_gpio)), "aucun GPIO ESP32-S3 dupliqué")
check(not [pin for pin in used_gpio if pin in range(22, 38) or pin in (19, 20, 43, 44)],
      "flash/PSRAM, USB Host et console UART préservés")
patch_header = (FW / "patch_types.h").read_text(encoding="utf-8")
source_body = re.search(r"enum class SourceId.*?\{(.*?)\n\};", patch_header, re.S).group(1)
dest_body = re.search(r"enum class DestinationId.*?\{(.*?)\n\};", patch_header, re.S).group(1)
source_ids = [x for x in re.findall(r"^\s*(\w+)\s*=\s*\d+", source_body, re.M) if x != "None"]
dest_ids = [x for x in re.findall(r"^\s*(\w+)\s*,", dest_body, re.M) if x not in ("None", "Count")]
check(len(source_ids) == 36, "SourceId contient 36 sources", str(len(source_ids)))
check(len(dest_ids) == 57, "DestinationId contient 57 destinations", str(len(dest_ids)))
patch_matrix_code = (FW / "patch_matrix.cpp").read_text(encoding="utf-8")
check(patch_matrix_code.count("{patch::DestinationId::") == 57,
      "57 bindings de destinations dans la matrice")
check("static_assert(sizeof(kBindings) / sizeof(kBindings[0]) == hw::kPatchDestinations)" in patch_matrix_code,
      "liaison compilation entre bindings et dimension canonique")
check("kOutputChainBytes" in cfg and "// 24" in cfg and "// 25" in cfg,
      "tailles commentées des chaînes 595/165 alignées V4.4.2")

# ---------------------------------------------------------------- looper RP2350
engine_h = (LOOP / "src" / "loop_engine.h").read_text(encoding="utf-8")
engine = (LOOP / "src" / "loop_engine.cpp").read_text(encoding="utf-8")
main = (LOOP / "src" / "main.cpp").read_text(encoding="utf-8")
display_h = (LOOP / "src" / "display.h").read_text(encoding="utf-8")
display = (LOOP / "src" / "display.cpp").read_text(encoding="utf-8")
link = (LOOP / "src" / "link.cpp").read_text(encoding="utf-8")
cmake_loop = (LOOP / "CMakeLists.txt").read_text(encoding="utf-8")
check("struct Controls" in engine_h and "struct Snapshot" in engine_h,
      "API LOOPER expose commandes et snapshot d'affichage")
check("std::atomic<uint32_t> command_mailbox" in engine and
      "std::atomic<uint32_t> control_bits" in engine,
      "échanges inter-cœurs sans data race évidente")
check("finalize_free_record" in engine and "free_record_count" in engine,
      "enregistrement libre terminé à la longueur réellement capturée")
check(all(token in engine for token in ("reverse", "half_speed", "fade", "speed")),
      "vitesse, inversion, demi-vitesse et fondu implémentés")
check("psram_or_malloc" in main and "hardware/psram.h" in main,
      "buffer audio alloué en PSRAM avec repli SRAM")
check("hardware_psram" in cmake_loop and "pimoroni_pga2350" in cmake_loop,
      "build ciblé PGA2350 et bibliothèque hardware_psram")
check("ST7796" in display_h and "480x320" in display_h,
      "pilote TFT ST7796S 480×320 déclaré")
check("uint16_t framebuffer" not in display.lower() and "void fill(" in display,
      "rendu direct par zones, sans framebuffer complet")
check(all(token in display for token in ("spi1", "kTftDc", "kTftCs", "kTftSck", "kTftMosi")),
      "brochage TFT SPI explicite")
check("P<l1>" in link and "set_controls" in link,
      "protocole UART transporte les huit commandes LOOPER")

# ---------------------------------------------------------------- façade / CSV
panel = (ROOT / "faces_avant" / "TR13_LOOPER.svg").read_text(encoding="utf-8")
check("TFT 3,5" in panel and "74.5" in panel,
      "face LOOPER contient la fenêtre TFT 3,5 pouces")
cvio_panel = (ROOT / "faces_avant" / "TR14_CVIO.svg").read_text(encoding="utf-8")
check("CV RÉELS" in cvio_panel and "PATCH LOGIQUE" in cvio_panel
      and "CV OUT D" in cvio_panel,
      "face CV I/O sépare prises réelles et patch logique")
perforations = (ROOT / "faces_avant" / "percages_faces_avant.csv").read_text(encoding="utf-8")
check(perforations.count("CV I/O;") == 40
      and perforations.count("CV I/O;CV_1;cv_physical_in") == 1
      and perforations.count("CV I/O;CV_1;cv_physical_out") == 1,
      "face CV I/O : 40 perçages dont 4 CV IN et 4 CV OUT physiques")
expected_csv = {
    "source_ids.csv": 36,
    "patch_destinations.csv": 57,
    "controls.csv": 124,
    "switches.csv": 82,
    "patch_matrix_wiring.csv": 93,
    "looper_tft_wiring.csv": 13,
    "cvio_conditioning.csv": 8,
    "cvio_front_ports.csv": 16,
}
for filename, rows in expected_csv.items():
    path = ROOT / "csv" / filename
    check(path.exists() and count_csv(path) == rows,
          f"{filename} : {rows} lignes", str(count_csv(path) if path.exists() else "absent"))

# ---------------------------------------------------------------- syntaxe/tests
for script in sorted((ROOT / "generateurs").glob("*.py")):
    try:
        py_compile.compile(str(script), doraise=True)
        check(True, f"syntaxe Python : {script.name}")
    except Exception as exc:  # pragma: no cover - rapport d'audit
        check(False, f"syntaxe Python : {script.name}", str(exc))

test_run = subprocess.run([str(ROOT / "tests" / "build_and_run.sh")],
                          cwd=ROOT, capture_output=True, text=True)
check(test_run.returncode == 0, "bancs de tests fonctionnels V4.4.2", test_run.stdout + test_run.stderr)

kicad_run = subprocess.run([sys.executable, str(ROOT / "generateurs" / "validate_kicad.py"),
                            "--root", str(ROOT)],
                           cwd=ROOT, capture_output=True, text=True)
check(kicad_run.returncode == 0,
      "schémas contrôlés structurellement (pas ERC natif)",
      kicad_run.stdout + kicad_run.stderr)
check("_0_1_0_1" not in "\n".join(path.read_text(encoding="utf-8")
                                       for path in (ROOT / "kicad").glob("*/*.kicad_sch")),
      "aucun suffixe unité/style KiCad dupliqué")

# ---------------------------------------------------------------- livrables
check((ROOT / "docs" / "ECRAN_LOOPER_3_5_SPI.md").exists(),
      "documentation écran 3,5 pouces")
check((ROOT / "docs" / "LOOPER_ET_CVIO.md").exists(),
      "documentation LOOPER et CV I/O")
check((ROOT / "bom" / "BOM_RC1_par_reference.csv").exists(),
      "BOM RC1 par repère")
check((ROOT / "bom" / "BOM_RC1_par_carte.csv").exists(),
      "BOM RC1 consolidée par carte")
active_schematics = "\n".join(path.read_text(encoding="utf-8")
                               for path in (ROOT / "kicad").glob("*/*.kicad_sch"))
check("CV I/O / Audio In" not in active_schematics,
      "schémas actifs : ancienne fausse entrée Audio In supprimée")
check("GPIO42 reserve au futur MIDI UART" not in active_schematics
      and "GPIO42 reste non câblé" not in active_schematics,
      "schémas actifs : GPIO42 affecté au LOOPER")

# ---------------------------------------------------------------- avertissements/bloquants
jumeau_app = (ROOT / "jumeau_numerique" / "app.js").read_text(encoding="utf-8")
check("name:'LOOPER'" in jumeau_app and "name:'CV I/O'" in jumeau_app,
      "jumeau numérique : façades LOOPER et CV I/O")
check("physicalInputs:['CV IN A'" in jumeau_app and "PORTS CV RÉELS" in jumeau_app,
      "jumeau numérique : huit ports CV physiques distincts du patch")
warn("moteur audio RP2350 non simulé" in jumeau_app,
     "Le jumeau représente l'interface LOOPER, mais pas encore son tampon audio RP2350/PSRAM.")
warn("take_save_request" in main and not any(token in main for token in ("f_mount", "sd_init_driver", "FatFs")),
     "La commande Sauver est transportée, mais le pilote microSD/persistance n'est pas encore implémenté.")
check((LOOP / "pico_sdk_import.cmake").exists(),
      "import CMake du Pico SDK fourni")

blocker(True, "LOOPER: pilote PIO esclave écrit, mais compilation Pico SDK et validation matérielle/DMA non effectuées.")
blocker(True,
        "Schéma LOOPER de prototype généré ; empreinte PGA2350, alimentation et audio non qualifiés.")
blocker(True,
        "CV I/O: schéma généré, simulation, démarrage et calibration non qualifiés.")
blocker("trous de fixation" in (ROOT / "docs" / "ECRAN_LOOPER_3_5_SPI.md").read_text(encoding="utf-8"),
        "Le gabarit et les perçages du TFT doivent être validés sur la référence réellement achetée.")

blocker(True, "Filtre SSI2164 désactivé et archivé: intégration analogique non terminée.")
blocker(True, "Pas de PCB routé, ERC natif ni DRC; choix mécaniques et protection à valider.")
print("\n=== AUDIT SYNTHÉ V4.5-RC1 — PROTOTYPE ===")
for item in PASS:
    print("  OK       " + item)
for item in WARN:
    print("  ATTENTION " + item)
for item in BLOCK:
    print("  BLOQUANT  " + item)
for item in FAIL:
    print("  ÉCHEC     " + item)
print(f"\n{len(PASS)} contrôles réussis, {len(WARN)} avertissement(s), "
      f"{len(BLOCK)} bloquant(s) fabrication, {len(FAIL)} échec(s) de cohérence")
sys.exit(1 if FAIL else 0)
