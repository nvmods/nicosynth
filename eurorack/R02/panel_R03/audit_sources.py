#!/usr/bin/env python3
"""Independent source DRC after refill, without rebuilding the R03 panel.
KiCad 10 CLI only. All native writes are restricted to copies in --out.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile
from generer_panel import panel_selection, R02, legacy_inventory

HERE=Path(__file__).resolve().parent

def run(cli, args, log):
    command=[cli,*map(str,args)]
    with log.open("w",encoding="utf-8") as f:
        f.write(subprocess.list2cmdline(command)+"\n")
        f.flush()
        try:
            rc=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT,timeout=180).returncode
        except subprocess.TimeoutExpired:
            rc=-1
        f.write(f"\nEXIT {rc}\n")
    return rc

def summarize(path):
    raw=path.read_text(encoding="utf-8-sig",errors="replace")
    violations=re.split(r"(?m)^\*\* Found \d+ unconnected pads",raw,maxsplit=1)[0]
    chunks=re.split(r"(?m)^\[([^\]]+)\]: ",violations)
    by_type=Counter(); severity=Counter(); critical=[]
    for typ,body in zip(chunks[1::2],chunks[2::2]):
        by_type[typ]+=1
        m=re.search(r"; (error|warning)\b",body)
        if m: severity[m[1]]+=1
        if typ in {"tracks_crossing","shorting_items","clearance","hole_clearance",
                   "copper_edge_clearance","starved_thermal","track_dangling"}:
            critical.append({"type":typ,"detail":body.strip().split("\n\n")[0]})
    unconnected=re.search(r"\*\* Found (\d+) unconnected pads",raw)
    found=re.search(r"\*\* Found (\d+) DRC violations",raw)
    if not unconnected or not found or int(found[1])!=sum(by_type.values()):
        raise RuntimeError("Incomplete or unexpected DRC report "+str(path))
    return {"types":dict(by_type),"severity":dict(severity),
            "unconnected":int(unconnected[1]),"critical_details":critical}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--build",type=Path,default=HERE/"build_electronique_v3",
                    help="Existing build supplying NS03 and the autonomous panel project")
    ap.add_argument("--out",type=Path,default=HERE/"audit_sources_v4")
    a=ap.parse_args(); build=a.build.resolve(); out=a.out.resolve()
    line=build/"NS03_LINE_CANDIDAT.kicad_pcb"
    projects=list(build.glob("NicoSynth_R03_*_2L_MOUSEBITES_NON_QUALIFIE.kicad_pro"))
    if not line.is_file() or len(projects)!=1:
        ap.error("Existing NS03 and exactly one panel project are required in --build; use a stock or historical build")
    project=projects[0]
    bundled=Path(sys.executable).parent/"kicad-cli.exe"
    cli=str(bundled) if bundled.is_file() else shutil.which("kicad-cli")
    if not cli: ap.error("kicad-cli not found")
    out.mkdir(parents=True,exist_ok=False)
    reports=out/"reports"; reports.mkdir()
    copies=out/"copies"; copies.mkdir()
    # Do not inherit exclusions from the panel project into this audit.
    common=json.loads(project.read_text(encoding="utf-8-sig"))
    ds=common["board"]["design_settings"]
    ds["drc_exclusions"]=[]
    common_edge=ds["rules"]["min_copper_edge_clearance"]
    sources={}
    for ident,source in panel_selection()["boards"]:
        p=(R02/source).resolve() if source is not None else line
        sources.setdefault(p,[]).append(ident)
    rows=[]; failures=[]
    for index,(source,ids) in enumerate(sources.items(),1):
        ident=ids[0]; print(f"[AUDIT] {index}/{len(sources)} {ident}",flush=True)
        item={"id":ident,"instances":ids,"source":str(source)}
        try:
            if not source.is_file(): raise FileNotFoundError(source)
            folder=copies/ident; folder.mkdir()
            staged=folder/source.name; shutil.copy2(source,staged)
            historical=legacy_inventory(source) is not None
            if historical:
                rc=run(cli,["pcb","upgrade","--force",staged],reports/(ident+"_upgrade.log"))
                if rc or legacy_inventory(staged) is not None:
                    raise RuntimeError("Legacy upgrade failed")
            else:
                for ext in (".kicad_pro",".kicad_dru"):
                    src=source.with_suffix(ext)
                    if src.is_file(): shutil.copy2(src,staged.with_suffix(ext))
            item["legacy_project_not_applied"]=historical
            for policy in ("source","common"):
                if policy=="common":
                    fd=folder/"common"; fd.mkdir()
                    board=fd/staged.name; shutil.copy2(staged,board)
                    board.with_suffix(".kicad_pro").write_text(json.dumps(common,indent=2),encoding="utf-8")
                else:
                    board=staged
                dest=reports/(ident+"_"+policy+".txt")
                rc=run(cli,["pcb","drc","--refill-zones","--exit-code-violations",
                            "-o",dest,board],reports/(ident+"_"+policy+"_console.log"))
                if rc not in (0,5) or not dest.is_file():
                    raise RuntimeError(f"{policy} DRC incomplete: exit {rc}")
                item[policy]={"exit_code":rc,**summarize(dest)}
            rows.append(item)
        except Exception as e:
            failures.append({"id":ident,"error":str(e)})
            print("[AUDIT] ECHEC "+ident+": "+str(e),flush=True)
    result={"status":"NON_QUALIFIE","common_edge_clearance_mm":common_edge,
            "refill_zones":True,"sources":rows,"failures":failures,
            "note":"Common project is a comparison baseline, not original or manufacturer qualification."}
    report=out/"rapport_sources.json"
    report.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    bundle=out/"Diagnostic_sources.zip"
    with zipfile.ZipFile(bundle,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.write(report,report.name)
        for p in reports.iterdir(): z.write(p,"reports/"+p.name)
    print(f"[AUDIT] {len(rows)}/{len(sources)} sources; archive {bundle}",flush=True)
    return 1 if failures else 0
if __name__=="__main__": sys.exit(main())
