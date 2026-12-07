from pathlib import Path
import argparse, csv, os, shutil, subprocess, sys, tempfile, time
from datetime import datetime
import xml.etree.ElementTree as ET
import json

ROOT = Path(__file__).resolve().parent

def locate():
    candidates = [os.environ.get("KICAD_CLI"), shutil.which("kicad-cli"), shutil.which("kicad-cli.exe")]
    if os.name == "nt":
        candidates += [str(p) for p in sorted((p for p in Path(os.environ.get("ProgramFiles", r"C:\Program Files")).glob("KiCad/*/bin/kicad-cli.exe") if p.parent.parent.name.startswith(("9.","10."))), key=lambda p: tuple(int(x) for x in p.parent.parent.name.split(".") if x.isdigit()), reverse=True)]
    for p in candidates:
        if p and Path(p).is_file():
            return p
    raise SystemExit("KiCad 9/10 CLI introuvable. Definir KICAD_CLI avec son chemin complet.")

def run(cli, args, log, cwd):
    try:
        r = subprocess.run([cli, *map(str,args)], cwd=cwd, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, errors="replace", timeout=180)
        log.write_text(r.stdout, encoding="utf-8")
        return r.returncode
    except (OSError, subprocess.TimeoutExpired) as exc:
        log.write_text(str(exc), encoding="utf-8")
        return 125

def net_signature(path):
    root = ET.parse(path).getroot()
    comps = sorted((c.get("ref"), c.findtext("value"), c.findtext("footprint")) for c in root.findall("./components/comp"))
    nets = sorted(tuple(sorted((n.get("ref"), n.get("pin")) for n in net.findall("node"))) for net in root.findall("./nets/net") if net.findall("node"))
    if not comps or not nets:
        raise ValueError("Netlist vide")
    return comps, nets

def main():
    parser = argparse.ArgumentParser(description="Migration KiCad 9/10 non destructive + ERC et comparaison de connectivite.")
    parser.add_argument("--cli", help="Chemin de kicad-cli")
    args = parser.parse_args()
    cli = args.cli or locate()
    version = subprocess.run([cli,"version"], capture_output=True,text=True,check=True).stdout.strip()
    if not version.startswith(("9.", "10.")):
        raise SystemExit("Version 9 ou 10 attendue, trouve: "+version)
    upgrade_probe = subprocess.run([cli,"sch","upgrade","--help"], capture_output=True, text=True)
    can_upgrade = upgrade_probe.returncode == 0
    print("KiCad:",version,"Migration CLI disponible:",can_upgrade)
    src = ROOT/"modules"
    work = Path(tempfile.mkdtemp(prefix="NicoSynth_R02_",dir=ROOT))
    copied = work/"modules"
    shutil.copytree(src,copied)
    reports = work/"rapports"
    reports.mkdir()
    manifest=json.loads((ROOT/"inventaire.json").read_text(encoding="utf-8"))
    rows=[]
    for i, rel in enumerate(manifest["legacy"]+manifest["native"],1):
        orig=work/rel
        stem=reports/f"{i:03d}_{orig.stem}"
        state="NATIF_SOURCE"; parity="NON_APPLICABLE"; erc="NON_FAIT"
        out=orig
        if orig.suffix==".sch":
            before=stem.with_suffix(".before.xml")
            pre=run(cli,["sch","export","netlist","--format","kicadxml","--output",before,orig],stem.with_suffix(".before.log"),orig.parent)
            if not can_upgrade:
                state="MIGRATION_GUI_REQUISE"
                result=run(cli,["sch","erc","--exit-code-violations","--output",stem.with_suffix(".erc.txt"),orig],stem.with_suffix(".erc.log"),orig.parent)
                erc="OK" if result==0 else f"A_CONTROLER_{result}"
                rows.append([rel,state,"NON_EFFECTUEE",erc])
                print(i,rel,state,erc,flush=True)
                continue
            out=orig.with_suffix(".kicad_sch")
            if out.exists():
                state="CONFLIT_FICHIER"; rows.append([rel,state,parity,erc]); continue
            rc=run(cli,["sch","upgrade",orig],stem.with_suffix(".upgrade.log"),orig.parent)
            if rc or not out.is_file():
                state="ECHEC_MIGRATION"; rows.append([rel,state,parity,erc]); continue
            state="MIGRE_A_CONTROLER"
            after=stem.with_suffix(".after.xml")
            post=run(cli,["sch","export","netlist","--format","kicadxml","--output",after,out],stem.with_suffix(".after.log"),out.parent)
            if pre==0 and post==0:
                try: parity="IDENTIQUE" if net_signature(before)==net_signature(after) else "DIFFERENCE"
                except (ValueError,ET.ParseError,OSError) as exc: parity="NON_COMPARABLE: "+str(exc)
            else: parity="EXPORT_IMPOSSIBLE"
        result=run(cli,["sch","erc","--exit-code-violations","--output",stem.with_suffix(".erc.txt"),out],stem.with_suffix(".erc.log"),out.parent)
        erc="OK" if result==0 else f"A_CONTROLER_{result}"
        rows.append([rel,state,parity,erc])
        print(i,rel,state,parity,erc,flush=True)
    with (work/"RESULTATS.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f,delimiter=";")
        writer.writerow(["source","migration","parite_netlist","erc"])
        writer.writerows(rows)
    print("Rapport:",work/"RESULTATS.csv")
    print("Aucun schema libere pour fabrication; controle des empreintes et validation electrique obligatoires.")
    return int(any(r[1] not in ("NATIF_SOURCE","MIGRE_A_CONTROLER") or r[2] not in ("NON_APPLICABLE","IDENTIQUE") or r[3]!="OK" for r in rows))

if __name__=="__main__":
    sys.exit(main())
