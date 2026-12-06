# -*- coding: utf-8 -*-
"""Contrôle croisé façade <-> schéma.

L'audit existant compare les données entre elles : machine.py, firmware, CSV,
BOM. Il ne peut pas voir qu'un organe est dessiné en façade sans exister dans
un schéma — c'est exactement le défaut qui a laissé passer sept touches de
transport et un encodeur inaccessibles, avec deux entrées du registre UI
câblées au +3V3 alors que le firmware lisait le bit correspondant.

Ce module vérifie donc l'autre sens : chaque perçage a-t-il une contrepartie
électrique, et chaque contrepartie a-t-elle un perçage.
"""
import collections
import os
import sys

import machine as M

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
KICAD = os.path.join(ROOT, "kicad")


def _sheet(name):
    from kiutils.schematic import Schematic
    return Schematic.from_file(os.path.join(KICAD, name, name + ".kicad_sch"))


def _symbols(sch):
    """Références groupées par préfixe alphabétique."""
    out = collections.Counter()
    for si in sch.symbolInstances:
        out[si.reference.rstrip("0123456789")] += 1
    return out


def _entries(sch, entry):
    """Compte les symboles par TYPE de composant et non par libellé : un
    libellé est du texte libre, il ne peut pas servir de critère fiable."""
    return sum(1 for ss in sch.schematicSymbols if ss.entryName == entry)


def _values(sch, prefix):
    return [si.value for si in sch.symbolInstances
            if si.reference.rstrip("0123456789") == prefix]


def _nets(sch):
    return collections.Counter(l.text for l in sch.labels)


def run(check):
    """`check(condition, libellé, détail)` est fourni par audit.py."""
    import panels as P

    # Reconstruit les façades exactement comme le générateur les produit,
    # élargissement automatique compris.
    built = {}
    for spec in P.TRANCHES:
        while True:
            try:
                built[spec["name"]] = P.build(spec)
                break
            except P.Overflow:
                spec["hp"] += 1
    built["MASTER"] = P.master_panel()

    def holes(name, kind):
        return sum(1 for h in built[name].holes if h[3] == kind)

    # ---------------------------------------------------------------- 1. façade maître
    # Le seul panneau dont les organes sont dessinés un par un dans un schéma.
    maitre = _sheet("face_maitre")
    sym = _symbols(maitre)
    nets = _nets(maitre)

    keys = len(M.MASTER["keys"])
    # SW = les touches de transport + l'encodeur + l'interrupteur secteur.
    check(sym["SW"] == keys + 2, "face maître : %d poussoirs de transport câblés" % keys,
          "%d symboles SW pour %d attendus" % (sym["SW"], keys + 2))
    check(holes("MASTER", "switch") == keys + 1,
          "face maître : perçages d'interrupteurs cohérents",
          "%d perçages" % holes("MASTER", "switch"))

    # Chaque touche doit avoir SA ligne vers le registre UI : un net partagé
    # ne peut pas véhiculer plusieurs contacts.
    for i in range(1, keys + 1):
        check(nets.get("KEY%d" % i, 0) >= 2, "face maître : KEY%d reliée au registre UI" % i,
              "%d occurrence(s)" % nets.get("KEY%d" % i, 0))
    check("SOFT_BUS" not in nets, "face maître : plus de net fourre-tout SOFT_BUS")

    # Volume stéréo : deux pistes solidaires, donc deux symboles pour un perçage.
    check(sym["RV"] == 2, "face maître : potentiomètre de volume stéréo (2 pistes)",
          str(sym["RV"]))
    check(holes("MASTER", "pot") == 2, "face maître : 2 axes (navigation et volume)",
          "%d perçages" % holes("MASTER", "pot"))
    check(holes("MASTER", "jack_635") == 3, "face maître : casque et deux sorties ligne",
          "%d perçages" % holes("MASTER", "jack_635"))
    check(holes("MASTER", "screen") == 1 and holes("MASTER", "display") == 1,
          "face maître : découpes écran et afficheur")

    # ---------------------------------------------------------- 2. registre UI saturé
    backplane = _sheet("backplane")
    bnets = _nets(backplane)
    for i in range(1, keys + 1):
        check(bnets.get("KEY%d" % i, 0) >= 2,
              "fond de panier : KEY%d arrive au 74HC165 UI" % i)
    # Aucun poussoir ne doit rester sur le fond de panier : il serait
    # inaccessible une fois la machine fermée.
    check(_symbols(backplane)["SW"] == 0,
          "fond de panier : aucun organe manipulable soudé dessus",
          "%d symbole(s) SW" % _symbols(backplane)["SW"])

    # ------------------------------------------------------------- 3. jacks de patch
    facade = _sheet("facade_patch")
    ndest = sum(len(t["ins"]) for t in M.TRANCHES)
    jacks = _entries(facade, "Jack_Mono_Switch")
    check(jacks == len(M.SOURCES) + ndest,
          "façade patch : %d jacks au schéma" % (len(M.SOURCES) + ndest),
          "%d trouvés" % jacks)
    # Un pilote complet par source : MOSFET en drain ouvert et résistance de
    # gate. C'est ce comptage qui a révélé le registre 74HC595 manquant.
    check(_entries(facade, "2N7002") == len(M.SOURCES),
          "façade patch : un 2N7002 par source", "%d" % _entries(facade, "2N7002"))
    check(_entries(facade, "74HC595") == M.PATCH_SOURCE_BYTES,
          "façade patch : %d registres de sélection" % M.PATCH_SOURCE_BYTES,
          "%d" % _entries(facade, "74HC595"))
    check(_entries(facade, "74HCS165") == M.PATCH_DEST_BYTES,
          "façade patch : %d registres de lecture" % M.PATCH_DEST_BYTES,
          "%d" % _entries(facade, "74HCS165"))

    panel_out = sum(holes(t["name"], "jack_out") for t in M.TRANCHES)
    panel_in = sum(holes(t["name"], "jack_in") for t in M.TRANCHES)
    check(panel_out == len(M.SOURCES), "façades : %d jacks de sortie percés" % len(M.SOURCES),
          "%d" % panel_out)
    check(panel_in == ndest, "façades : %d jacks d'entrée percés" % ndest, "%d" % panel_in)

    # ------------------------------------------- 4. commandes et interrupteurs par tranche
    for t in M.TRANCHES:
        name = t["name"]
        # Les entrées ADC ne sont pas des organes : elles occupent un canal MUX
        # mais n'ont aucun perçage en façade.
        expected_pots = len(t.get("pots", [])) + len(t.get("steps", []))
        check(holes(name, "pot") == expected_pots,
              "%s : %d potentiomètres percés" % (name, expected_pots),
              "%d" % holes(name, "pot"))
        check(holes(name, "fader") == len(t.get("faders", [])),
              "%s : %d faders percés" % (name, len(t.get("faders", []))))
        check(holes(name, "switch") == len(t["switches"]),
              "%s : %d interrupteurs percés" % (name, len(t["switches"])),
              "%d" % holes(name, "switch"))
        check(len(M.controls(t)) <= M.CONTROLS_PER_TRANCHE,
              "%s : canaux MUX suffisants" % name)

    # La carte tranche est générique : elle ne montre pas les organes eux-mêmes
    # mais le connecteur qui les reçoit. On vérifie sa capacité.
    tranche = _sheet("tranche")
    tnets = _nets(tranche)
    raw = [k for k in tnets if k.startswith("CTRL_RAW")]
    worst = max(len(M.controls(t)) for t in M.TRANCHES)
    check(len(raw) >= worst,
          "carte tranche : connecteur de commandes assez large (%d voies)" % worst,
          "%d voies câblées" % len(raw))

    # ------------------------------------------------------------- 5. LED de pas
    step_leds = sum(len(t.get("steps", [])) for t in M.TRANCHES)
    seq = _sheet("sequenceur")
    seq_conn = [v for v in _values(seq, "J") if "LED de pas" in v]
    check(len(seq_conn) * 8 >= step_leds,
          "séquenceur : %d LED de pas desservies par le MAX7219" % step_leds,
          "%d connecteur(s)" % len(seq_conn))

    # ------------------------------------------------------- 6. LED de source
    check(_entries(facade, "LED") == len(M.SOURCES),
          "façade patch : une LED par jack de sortie", "%d" % _entries(facade, "LED"))


if __name__ == "__main__":
    ok, ko = [], []

    def check(cond, label, detail=""):
        (ok if cond else ko).append(label + (("  -> " + detail) if detail and not cond else ""))

    run(check)
    for line in ok:
        print("  ok    " + line)
    for line in ko:
        print("  ECHEC " + line)
    print("\n%d contrôles façade/schéma passés, %d échec(s)" % (len(ok), len(ko)))
    sys.exit(1 if ko else 0)
