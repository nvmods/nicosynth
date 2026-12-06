# -*- coding: utf-8 -*-
"""Régénère les fichiers du firmware qui dépendent de la définition machine."""
import os, re, math
import machine as M

FW = os.environ.get("FWDIR", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "firmware", "main"))


def wrap(items, per_line, indent="  ", sep=", "):
    out = []
    for i in range(0, len(items), per_line):
        out.append(indent + sep.join(items[i:i + per_line]) + ("," if i + per_line < len(items) else ""))
    return "\n".join(out)


def patch_file(path, pairs):
    s = open(path, encoding="utf-8").read()
    for old, new in pairs:
        assert old in s, "motif introuvable dans %s : %.60s" % (path, old)
        s = s.replace(old, new)
    open(path, "w", encoding="utf-8").write(s)


# ------------------------------------------------------------------- config.h
_CAMEL = {"VCO1": "Vco1", "VCO2": "Vco2", "VCF": "Vcf", "ENV": "Env", "LFO": "Lfo",
          "MIX": "Mix", "VCA": "Vca", "SEQA": "SeqA", "SEQB": "SeqB", "FX": "Fx",
          "RND": "Rnd", "UTIL": "Util"}


def _camel(key):
    return _CAMEL.get(key, key.title())


def gen_config():
    p = os.path.join(FW, "config.h")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"constexpr int kNumTranches   = \d+;",
               "constexpr int kNumTranches   = %d;" % len(M.TRANCHES), s)
    s = re.sub(r"constexpr int kControlsPerTranche = \d+;",
               "constexpr int kControlsPerTranche = %d;" % M.CONTROLS_PER_TRANCHE, s)
    s = re.sub(r"constexpr int kPatchSources\s+= \d+;",
               "constexpr int kPatchSources       = %d;" % len(M.SOURCES), s)
    s = re.sub(r"constexpr int kPatchDestinations\s+= \d+;",
               "constexpr int kPatchDestinations  = %d;" % sum(len(t["ins"]) for t in M.TRANCHES), s)
    idx = {t["key"]: i for i, t in enumerate(M.TRANCHES)}
    block = ("\n// Index des tranches dans la chaîne, généré depuis machine.py.\n"
             + "\n".join("constexpr int kTranche%s = %d;" % (_camel(k), i)
                          for k, i in idx.items()) + "\n")
    s, n = re.subn(
        r"\n(?:\s*// Index des tranches dans la chaîne.*?\n)?\s*// --- Audio :",
        "\n" + block + "\n// --- Audio :", s, count=1, flags=re.S)
    assert n == 1, "marqueur Audio introuvable dans config.h"
    open(p, "w", encoding="utf-8").write(s)


# --------------------------------------------------------------- parameters.h
def gen_parameters():
    p = os.path.join(FW, "parameters.h")
    s = open(p, encoding="utf-8").read()
    body = wrap([x for x in M.PARAMS], 6) + ",\n  Count"
    s = re.sub(r"enum class Param : uint16_t \{.*?\n\};",
               "enum class Param : uint16_t {\n%s\n};" % body, s, flags=re.S)
    open(p, "w", encoding="utf-8").write(s)


# --------------------------------------------------------------- patch_types
# Nom de champ pour chaque source. La correspondance est explicite plutôt que
# déduite : une règle automatique produirait "atten_a_out" là où le moteur
# attend "atten_a". L'assertion garantit qu'aucune source n'est oubliée — c'est
# exactement l'oubli qui rendait douze sources muettes en V4.3.
FRAME_FIELD = {
 "Vco1Saw": "vco1_saw", "Vco1Pulse": "vco1_pulse", "Vco2Saw": "vco2_saw",
 "Vco2Pulse": "vco2_pulse", "Noise": "noise", "VcfOut": "vcf_out",
 "VcaOut": "vca_out", "DriveOut": "drive_out", "FxOut": "fx_out",
 "EnvVcf": "env_vcf", "EnvVca": "env_vca", "Lfo1": "lfo1", "Lfo2": "lfo2",
 "SeqCv": "seq_cv", "SeqGate": "seq_gate", "Velocity": "velocity",
 "Vco1Sub": "vco1_sub", "MixOut": "mix_out", "SampleHold": "sample_hold",
 "RandomOut": "random_out", "SlewOut": "slew_out", "AttenAOut": "atten_a",
 "AttenBOut": "atten_b", "CvMixOut": "cv_mix", "SeqCv2": "seq_cv2",
 "SeqGate2": "seq_gate2", "SeqAccent": "seq_accent", "ClockOut": "clock_out",
 "KickOut": "kick_out", "SnareOut": "snare_out", "HatsOut": "hats_out",
 "PercOut": "perc_out",
 "CvInA": "cv_in_a", "CvInB": "cv_in_b", "CvInC": "cv_in_c", "CvInD": "cv_in_d",
}


def gen_graph_router():
    missing = [e for _, e, _, _ in M.SOURCES if e not in FRAME_FIELD]
    assert not missing, "sources sans champ de trame : %s" % missing

    fields = "\n".join("  float %s = 0.0f;" % FRAME_FIELD[e] for _, e, _, _ in M.SOURCES)
    p = os.path.join(FW, "graph_router.h")
    s = open(p, encoding="utf-8").read()
    s, n = re.subn(
        r"(?:\s*//[^\n]*\n)*\s*struct SourceFrame \{.*?\n\};",
        "\n\n// Un champ par source de patch. Généré depuis machine.py : toute source\n"
        "// absente d'ici renverrait silencieusement 0.\n"
        "struct SourceFrame {\n%s\n};" % fields, s, count=1, flags=re.S)
    assert n == 1, "struct SourceFrame introuvable"
    open(p, "w", encoding="utf-8").write(s)

    cases = "\n".join("    case SourceId::%s: return f.%s;" % (e, FRAME_FIELD[e])
                      for _, e, _, _ in M.SOURCES)
    p = os.path.join(FW, "graph_router.cpp")
    s = open(p, encoding="utf-8").read()
    s, n = re.subn(r"float source_value\(SourceId source, const SourceFrame& f\) \{.*?\n\}\n",
                   "float source_value(SourceId source, const SourceFrame& f) {\n"
                   "  switch (source) {\n%s\n    case SourceId::None:\n"
                   "    default: return 0.0f;\n  }\n}\n" % cases, s, flags=re.S)
    assert n == 1, "source_value() introuvable"
    open(p, "w", encoding="utf-8").write(s)


def gen_patch_types():
    src = ["  None = 0,"] + ["  %s = %d," % (e, i) for i, e, _, _ in M.SOURCES]
    src[-1] = src[-1].rstrip(",")
    dests = [d for t in M.TRANCHES for (_, d, _) in t["ins"]]
    dst = ["  None = 0,"] + ["  %s," % d for d in dests] + ["  Count"]

    p = os.path.join(FW, "patch_types.h")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"(?:^// .*sources.*\n)*enum class SourceId : uint8_t \{.*?\n\};",
               "// %d sources logiques, balayées par %d x 74HC595 en V4.4.2.\n"
               "enum class SourceId : uint8_t {\n%s\n};" %
               (len(M.SOURCES), M.PATCH_SOURCE_BYTES, "\n".join(src)), s, flags=re.S | re.M)
    s = re.sub(r"enum class DestinationId : uint8_t \{.*?\n\};",
               "enum class DestinationId : uint8_t {\n%s\n};" % "\n".join(dst), s, flags=re.S)
    open(p, "w", encoding="utf-8").write(s)

    groups = {"Audio": [], "Modulation": [], "Gate": []}
    for i, e, _, typ in M.SOURCES:
        groups[typ].append(e)
    blocks = []
    for typ in ("Audio", "Modulation", "Gate"):
        cases = "\n".join("    case SourceId::%s:" % e for e in groups[typ])
        blocks.append("%s\n      return SignalType::%s;" % (cases, typ))
    p = os.path.join(FW, "patch_types.cpp")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"SignalType source_type\(SourceId s\) \{.*?\n\}\n",
               "SignalType source_type(SourceId s) {\n  switch (s) {\n%s\n\n    default:\n"
               "      return SignalType::None;\n  }\n}\n" % "\n\n".join(blocks),
               s, flags=re.S)
    open(p, "w", encoding="utf-8").write(s)


# --------------------------------------------------------------- patch_matrix
def gen_patch_matrix():
    lines = []
    for t in M.TRANCHES:
        for _, dest, acc in t["ins"]:
            lines.append("  {patch::DestinationId::%s,patch::AcceptedType::%s}," % (dest, acc))
    bind = ("constexpr DestinationBinding kBindings[] = {\n%s\n};" % "\n".join(lines))
    p = os.path.join(FW, "patch_matrix.cpp")
    s = open(p, encoding="utf-8").read()
    s, n = re.subn(r"constexpr DestinationBinding kBindings\[\] = \{.*?\n\};",
                   bind, s, flags=re.S)
    assert n == 1, "table kBindings introuvable dans patch_matrix.cpp"
    s = re.sub(r"constexpr int kSettleUs = \d+;",
               "constexpr int kSettleUs = %d;" % M.PATCH_SETTLE_US, s)
    open(p, "w", encoding="utf-8").write(s)


# ---------------------------------------------------------------- control_bus
def gen_control_bus():
    rows = []
    for t in M.TRANCHES:
        ctl = [p for _, p in M.controls(t)]
        ctl += ["Count"] * (M.CONTROLS_PER_TRANCHE - len(ctl))
        rows.append(" {" + ",".join("Param::" + c for c in ctl) + "}")
    table = ("constexpr Param map[hw::kNumTranches][hw::kControlsPerTranche] = {\n"
             + ",\n".join(rows) + "\n};\n")
    p = os.path.join(FW, "control_bus.cpp")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"constexpr Param map\[hw::kNumTranches\]\[hw::kControlsPerTranche\] = \{.*?\n\};\n",
               table, s, flags=re.S)
    s = s.replace("// %d commandes analogiques par tranche (canaux MUX 0..%d).",
                  "// %d commandes analogiques par tranche (canaux MUX 0..%d).\n"
                  "// Ordre : faders, puis pas de séquenceur, puis potentiomètres."
                  % (M.CONTROLS_PER_TRANCHE, M.CONTROLS_PER_TRANCHE - 1))
    open(p, "w", encoding="utf-8").write(s)


if __name__ == "__main__":
    M.check()
    gen_config(); gen_parameters(); gen_patch_types(); gen_graph_router()
    gen_patch_matrix(); gen_control_bus()
    print("firmware régénéré :", len(M.TRANCHES), "tranches,", len(M.SOURCES), "sources")
