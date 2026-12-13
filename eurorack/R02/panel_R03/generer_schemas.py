#!/usr/bin/env python3
"""Build a hierarchical KiCad 10 review schematic from the electronic panel.
No forward annotation, no original files modified, no release to fabrication.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback
import uuid
import xml.etree.ElementTree as ET
from generer_panel import PRESETS, panel_selection, order_inventory, R02

HERE=Path(__file__).resolve().parent
PROJECT="NicoSynth_R03_SCHEMA"
TOKEN=re.compile(r'"(?:\\.|[^"\\])*"|[()]|[^\s()"]+')
def read_sexpr(path):
    stack=[]; root=None
    for tok in TOKEN.findall(path.read_text(encoding="utf-8-sig")):
        if tok=="(":
            node=[]
            if stack: stack[-1].append(node)
            else:
                if root is not None: raise ValueError("Multiple roots")
                root=node
            stack.append(node)
        elif tok==")": stack.pop()
        else: stack[-1].append(tok)
    if stack or root is None: raise ValueError("Invalid S-expression")
    return root
def q(s): return json.dumps(str(s),ensure_ascii=False)
def unq(s):
    if s.startswith('"'): return s[1:-1].replace(r'\"','"').replace(r'\\','\\')
    return s
def children(n,k): return [x for x in n if isinstance(x,list) and x and x[0]==k]
def child(n,k): return next(iter(children(n,k)),None)
def prop(n,k): return next((x for x in children(n,"property") if unq(x[1])==k),None)
def dump(n):
    if not isinstance(n,list): return n
    return "("+" ".join(map(dump,n))+")"
def save(path,n): path.write_text(dump(n)+"\n",encoding="utf-8")
def uid(): return str(uuid.uuid4())
def replace_child(n,k,x):
    n[:]=[y for y in n if not (isinstance(y,list) and y and y[0]==k)]
    n.append(x)
def reuuid(n):
    if not isinstance(n,list): return
    if n and n[0]=="uuid": n[1]=q(uid())
    else:
        for x in n: reuuid(x)

def cli_path():
    for path in (Path(sys.executable).parent/"kicad-cli.exe",Path(sys.executable).parent/"kicad-cli"):
        if path.is_file(): return str(path)
    return shutil.which("kicad-cli") or sys.exit("kicad-cli not found")
def run(cli, args, log, optional=False):
    log.parent.mkdir(parents=True,exist_ok=True)
    command=[cli,*map(str,args)]
    with log.open("w",encoding="utf-8") as f:
        f.write("COMMAND: "+subprocess.list2cmdline(command)+"\n")
        f.flush()
        try:
            p=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT,timeout=180)
            code=p.returncode
        except subprocess.TimeoutExpired:
            code=-1
            f.write("\nTIMEOUT\n")
        f.write(f"\nEXIT: {code} (0x{code & 0xFFFFFFFF:08X})\n")
    if code:
        tail="\n".join(log.read_text(encoding="utf-8",errors="replace").splitlines()[-12:])
        print(f"[SCH] CLI echec {log.name}:\n{tail}",flush=True)
        if not optional: raise RuntimeError(f"CLI failure {code}: {log}\n{tail}")
    return code==0
def netlist(cli,sch,dest,log,optional=False):
    return run(cli,["sch","export","netlist","--format","kicadxml","-o",dest,sch],log,optional) and dest.is_file()
def netdata(path, suffix=""):
    t=ET.parse(path)
    comps={c.attrib["ref"]+suffix for c in t.findall("./components/comp")}
    groups=Counter()
    for net in t.findall("./nets/net"):
        nodes=frozenset((n.attrib["ref"]+suffix,n.attrib["pin"]) for n in net.findall("node"))
        if nodes: groups[nodes]+=1
    return comps,groups
def source_sch(p):
    for ext in (".kicad_sch",".sch"):
        s=p.with_suffix(ext)
        if s.is_file(): return s
    raise FileNotFoundError(p)
def copy_lib_table(src,dest):
    tab=src.parent/"sym-lib-table"
    if not tab.is_file(): return
    txt=tab.read_text(encoding="utf-8-sig")
    # Keep upstream relative paths resolvable in the isolated staging folder.
    def uri(m):
        p=(src.parent/m.group(1)).resolve()
        return '(uri '+q(p.as_posix())+')'
    txt=re.sub(r'\(uri\s+"\$\{KIPRJMOD\}/([^"]+)"\)',uri,txt)
    (dest/"sym-lib-table").write_text(txt,encoding="utf-8")

def stage_once(cli,source,folder,with_project):
    folder.mkdir(parents=True)
    sch=folder/source.name; shutil.copy2(source,sch)
    for p in source.parent.glob("*.lib"): shutil.copy2(p,folder/p.name)
    for p in source.parent.glob("*.kicad_sym"): shutil.copy2(p,folder/p.name)
    if with_project:
        for ext in (".kicad_pro",".pro"):
            p=source.with_suffix(ext)
            if p.is_file(): shutil.copy2(p,folder/p.name)
    copy_lib_table(source,folder)
    before=folder/"original.xml"
    before_ok=netlist(cli,sch,before,folder/"original_netlist.log",True)
    run(cli,["sch","upgrade","--force",sch],folder/"upgrade.log")
    native=sch.with_suffix(".kicad_sch")
    if not native.exists() and sch.read_text(encoding="utf-8-sig").lstrip().startswith("(kicad_sch"):
        shutil.copy2(sch,native)
    if not native.is_file(): raise RuntimeError("No upgraded .kicad_sch: "+str(source))
    after=folder/"native.xml"
    netlist(cli,native,after,folder/"native_netlist.log")
    native_refs,native_groups=netdata(after)
    if not native_refs or not native_groups:
        raise RuntimeError("Empty component or net inventory: "+str(source))
    if before_ok and netdata(before)!=netdata(after):
        raise RuntimeError("Migration changed netlist: "+str(source))
    if source.suffix.lower()==".sch":
        # Legacy source explicitly records physical component references.
        # Unit duplicates are normal; power symbols (#...) are not footprints.
        raw=source.read_text(encoding="utf-8-sig")
        legacy_refs={m.group(1) for m in re.finditer(r"(?m)^L\s+\S+\s+(\S+)\s*$",raw)
                     if not m.group(1).startswith("#")}
        if legacy_refs!=native_refs:
            raise RuntimeError("Legacy reference inventory differs: missing "+
                str(sorted(legacy_refs-native_refs))+"; extra "+str(sorted(native_refs-legacy_refs)))
    return native,after,before_ok

def stage(cli,source,folder):
    # The PCB logs demonstrated that the old .pro sidecar can affect
    # native loading. Keep symbol tables/libraries in BOTH attempts.
    folder.mkdir(parents=True)
    order=(False,True) if source.suffix.lower()==".sch" else (True,False)
    failures=[]
    for with_project in order:
        mode="with_project" if with_project else "schematic_only"
        print(f"[SCH] Migration {source.name}: {mode}",flush=True)
        try:
            return stage_once(cli,source,folder/mode,with_project)
        except Exception as e:
            failures.append(mode+": "+str(e))
            print("[SCH] ECHEC "+failures[-1],flush=True)
            (folder/mode/"exception.txt").write_text(traceback.format_exc(),encoding="utf-8")
    raise RuntimeError("\n".join(failures))

def isolate(n,ident,rootid,sheetid,index):
    if children(n,"sheet"): raise RuntimeError("Nested source sheets require explicit migration")
    reuuid(n)
    # KiCad global labels and global power symbols must not connect different
    # detachable boards. Prefix global names (including matching local labels).
    names={unq(x[1]) for x in children(n,"global_label")}
    libs=child(n,"lib_symbols")
    if libs is None: raise RuntimeError("Missing embedded symbols")
    power_ids={unq(x[1]) for x in children(libs,"symbol") if child(x,"power") is not None}
    symbols=children(n,"symbol")
    def power(s):
        return any(unq(x[1]) in power_ids for k in ("lib_id","lib_name") for x in children(s,k))
    for s in symbols:
        if power(s) and prop(s,"Value") is not None: names.add(unq(prop(s,"Value")[2]))
    for kind in ("global_label","label"):
        for x in children(n,kind):
            if unq(x[1]) in names: x[1]=q(ident+"_"+unq(x[1]))
    for s in symbols:
        if power(s) and prop(s,"Value") is not None:
            v=prop(s,"Value"); v[2]=q(ident+"_"+unq(v[2]))
        ref=prop(s,"Reference")
        if ref is None: raise RuntimeError("Symbol without reference")
        newref=unq(ref[2])+"_"+str(index)
        ref[2]=q(newref)
        unit=child(s,"unit")
        replace_child(s,"instances",["instances",["project",q(PROJECT),
            ["path",q("/"+rootid+"/"+sheetid),["reference",q(newref)],["unit",unit[1] if unit else "1"]]]])
    n[:]=[x for x in n if not (isinstance(x,list) and x and x[0] in ("sheet_instances","symbol_instances"))]
    return n

def sheet(ident,file,rootid,sheetid,index,columns=4):
    x=20+((index-1)%columns)*65; y=25+((index-1)//columns)*30
    return ["sheet",["at",str(x),str(y)],["size","55","17"],["fields_autoplaced"],
       ["stroke",["width","0"],["type","default"]],["fill",["color","0","0","0","0"]],
       ["uuid",q(sheetid)],
       ["property",q("Sheetname"),q(ident),["at",str(x),str(y-1),"0"],
        ["effects",["font",["size","1.27","1.27"]],["justify","left","bottom"]]],
       ["property",q("Sheetfile"),q(file),["at",str(x),str(y+18),"0"],
        ["effects",["font",["size","1.27","1.27"]],["justify","left","top"]]],
       ["instances",["project",q(PROJECT),["path",q("/"+rootid),["page",q(index+1)]]]]]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,help="New output directory")
    ap.add_argument("--preset",choices=PRESETS,default="stock")
    ap.add_argument("--config",type=Path,help="Same custom configuration as the panel")
    ap.add_argument("--panel",type=Path,help="Existing generated electronic panel; copy for conversion, never forward annotate")
    args=ap.parse_args()
    try: selection=panel_selection(args.preset,args.config)
    except (ValueError,OSError) as exc: ap.error(str(exc))
    inventory=order_inventory(selection)
    if args.panel:
        if not args.panel.is_file(): ap.error("Panel file not found")
        report_path=args.panel.parent/"rapport.json"
        if not report_path.is_file(): ap.error("Panel rapport.json required to verify configuration")
        panel_report=json.loads(report_path.read_text(encoding="utf-8-sig"))
        if [i["id"] for i in panel_report["items"]]!=[i for i,_ in selection["boards"]]:
            ap.error("Panel and schematic selection/order differ; use the same preset or config")
        if "order" in panel_report and panel_report["order"]!=inventory:
            ap.error("Panel order inventory differs from schematic selection")
        # Also compare actual source paths for reports produced before the new presets.
        for item,(_,source) in zip(panel_report["items"],selection["boards"]):
            if source is not None and item["source"]!=source:
                ap.error("Panel source path differs: "+item["id"])
    out=(args.out or HERE/("build_schemas_"+selection["name"].lower())).resolve()
    out.mkdir(parents=True,exist_ok=False)
    cli=cli_path(); stages=out/"sources"; stages.mkdir()
    review=out/"schema_global_NON_QUALIFIE"; review.mkdir()
    rootid=uid(); expected_refs=set(); expected_groups=Counter(); rows=[]; sheets=[]; cache={}; failures=[]; version=None
    line=R02.parent/"R01/modules_nicosynth/NS03_LINE/NS03_LINE.kicad_sch"
    sources=[(i,source_sch(R02/p) if p is not None else line) for i,p in selection["boards"]]
    total=len(sources)
    columns=4 if total<=20 else 8
    for index,(ident,source) in enumerate(sources,1):
        print(f"[SCH] {index}/{total} {ident}",flush=True)
        try:
            if source not in cache: cache[source]=stage(cli,source,stages/ident)
            native,xml,before_ok=cache[source]
            refs,groups=netdata(xml,"_"+str(index))
            if expected_refs&refs: raise RuntimeError("Duplicate reference")
            n=read_sexpr(native)
            v=child(n,"version")
            if version is None: version=v
            elif v!=version: raise RuntimeError("Mixed native schematic versions after upgrade")
            sid=uid(); filename=ident+".kicad_sch"
            isolate(n,ident,rootid,sid,index)
            save(review/filename,n); sheets.append(sheet(ident,filename,rootid,sid,index,columns))
            expected_refs.update(refs); expected_groups.update(groups)
            rows.append({"id":ident,"source":str(source),"native":str(native),"migration_parity":before_ok,
                         "components":len(refs),"nets":sum(groups.values()),"panel_ref_suffix":"_"+str(index)})
        except Exception as e:
            print(f"[SCH] ECHEC {ident}: {e}",flush=True)
            failures.append({"id":ident,"source":str(source),"error":str(e),"traceback":traceback.format_exc()})
    report={"status":"NON_QUALIFIE","order":inventory,"sheets":rows,"failures":failures}
    rp=out/"rapport_schemas.json"
    def write_report(): rp.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    write_report()
    print(f"[SCH] Bilan: {len(rows)}/{total} feuilles preparees; {len(failures)} echecs",flush=True)
    if failures:
        for item in failures: print(f"[SCH] BLOQUANT {item['id']}: {item['error']}",flush=True)
        raise RuntimeError("Incomplete source schematics; see "+str(rp))
    root=["kicad_sch",version,["generator",q("eeschema")],["uuid",q(rootid)],["paper",q("A4" if total<=20 else "A1")],
          ["title_block",["title",q("NicoSynth R03 - "+selection["name"]+" - cartes independantes")],
           ["comment","1",q("Revue uniquement - pas de mise a jour PCB")]],["lib_symbols"],*sheets,
          ["sheet_instances",["path",q("/"),["page",q("1")]]]]
    rootfile=review/(PROJECT+".kicad_sch")
    save(rootfile,root)
    globalxml=out/"schema_global.xml"
    try:
        netlist(cli,rootfile,globalxml,out/"global_netlist.log")
        refs,groups=netdata(globalxml)
    except Exception as e:
        report["global_netlist_error"]=str(e)
        write_report()
        raise
    report["hierarchy_parity"]=(refs==expected_refs and groups==expected_groups)
    report["missing_refs"]=sorted(expected_refs-refs); report["extra_refs"]=sorted(refs-expected_refs)
    report["missing_net_groups"]=len(expected_groups-groups)
    report["extra_net_groups"]=len(groups-expected_groups)
    write_report()
    if not report["hierarchy_parity"]:
        raise RuntimeError("Hierarchy netlist differs; do not use global schematic as electrical source")
    run(cli,["sch","export","pdf","-o",out/"NicoSynth_R03_schemas.pdf",rootfile],out/"pdf.log")
    run(cli,["sch","erc","--exit-code-violations","-o",out/"ERC_GLOBAL.txt",rootfile],out/"erc.log",True)
    if args.panel:
        if not args.panel.is_file(): raise FileNotFoundError(args.panel)
        dest=out/"conversion_eagle_NON_QUALIFIE"; dest.mkdir()
        shutil.copytree(review,dest/"schemas")
        shutil.copy2(args.panel,dest/"panel_source.kicad_pcb")
        for ext in (".kicad_pro",".kicad_dru"):
            side=args.panel.with_suffix(ext)
            if side.is_file(): shutil.copy2(side,dest/("panel_source"+ext))
        shutil.copy2(globalxml,dest/"schema_global.xml")
        report["conversion_input"]=str(dest)
        report["panel_schematic_pair_verified"]=False
    write_report()
    print("[SCH] Hierarchy parity OK, still NON_QUALIFIE. See "+str(rp))
    return 0
if __name__=="__main__": sys.exit(main())
