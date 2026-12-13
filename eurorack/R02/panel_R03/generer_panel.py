#!/usr/bin/env python3
"""NicoSynth R03: build ONE detachable, unqualified 2-layer panel using KiCad 9 + KiKit.
Run from KiCad Command Prompt: python generer_panel.py
No source PCB is modified. No fabrication output is released.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import faulthandler
import importlib.metadata
import re

def native_init():
    global p, Panel, Origin, findBoardBoundingBox, Polygon, LineString, box, unary_union
    faulthandler.enable()
    import pcbnew as p
    from kikit.panelize import Panel, Origin, findBoardBoundingBox
    from shapely.geometry import Polygon, LineString, box
    from shapely.ops import unary_union

def step(message):
    print("[R03] " + message, flush=True)

def exit_description(code):
    return f"{code} (0x{code & 0xFFFFFFFF:08X})"

def child_command(*args):
    return [sys.executable, "-u", "-X", "faulthandler", str(Path(__file__).resolve()), *map(str,args)]

def run_probe(mode, args, log):
    with log.open("w", encoding="utf-8") as file:
        result = subprocess.run(child_command(mode,*args),stdout=file,stderr=subprocess.STDOUT)
    if result.returncode:
        step("ECHEC " + str(log.name) + " : " + exit_description(result.returncode))
        # Print the useful end of the isolated native crash/traceback.
        lines=log.read_text(encoding="utf-8",errors="replace").splitlines()
        for row in lines[-24:]:
            print(row,flush=True)
        return False
    return True

HERE = Path(__file__).resolve().parent
R02 = HERE.parent
CAT = "modules/importes/hagiwo_cats/Modules/"
def cats(module, side, filename):
    return CAT + module + "/Electronics/" + side + "/" + filename + ".kicad_pcb"

# All module sources remain inventoried, but decorative fronts are panelized separately.
SOURCES = [
    ("VCO1", "modules/OSC_AS3340/3340_vco.kicad_pcb"),
    ("VCO2", "modules/OSC_AS3340/3340_vco.kicad_pcb"),
    # Diode Ladder upstream is unfinished: 65 footprints, zero tracks.
    # Preserve it in R02, but use the routed Vactrol alternative for this panel.
    ("VCF_MAIN", cats("Standard Line/Vactrol VCF", "Main", "Vactrol VCF - Main")),
    ("VCF_FRONT", cats("Standard Line/Vactrol VCF", "Front", "Vactrol VCF - Front")),
    *[(f"ADSR{i}_{side.upper()}", f"modules/analog_rafaelmartins/modules/as3310-adsr/pcb/{side}/as3310-adsr_{side}.kicad_pcb")
      for i in (1, 2) for side in ("back", "front")],
    ("VCA", "modules/analog_rafaelmartins/modules/as3360-vca/pcb/as3360-vca.kicad_pcb"),
    ("MIX_MAIN", cats("Standard Line/4Ch Mixer", "Main", "4CH Mixer")),
    ("MIX_FRONT", cats("Standard Line/4Ch Mixer", "Front", "4CH Mixer Front")),
    ("LFO_MAIN", cats("HAGIWO/Sync LFO", "Main", "HAGIWO Sync LFO Main")),
    ("LFO_FRONT", cats("HAGIWO/Sync LFO", "Front", "HAGIWO Sync LFO Front")),
    ("MULT_MAIN", cats("Slim Line/Buffered Multiple", "Main", "Buffered Multiple Main")),
    ("MULT_FRONT", cats("Slim Line/Buffered Multiple", "Front", "Buffered Multiple Front")),
    *[(f"ATT{i}_{side.upper()}", cats("Slim Line/Single Attenuator", side, name))
      for i in (1, 2) for side, name in (("Main", "Single Attenuator"), ("Front", "Front"))],
    ("SEQ_MAIN", cats("Standard Line/Baby8 Sequencer", "Main", "Baby 8")),
    ("SEQ_FRONT", cats("Standard Line/Baby8 Sequencer", "Front", "Baby8 Front")),
    ("SCOPE_MAIN", cats("HAGIWO/Display", "Main", "HAGIWO Display Main")),
    ("SCOPE_FRONT", cats("HAGIWO/Display", "Front", "HAGIWO Display Front")),
    ("RING_MAIN", cats("HAGIWO/Ringfolder", "Main", "HAGIWO Ring Modulator Main")),
    ("RING_FRONT", cats("HAGIWO/Ringfolder", "Front", "HAGIWO Ringfolder Front")),
]
# Verified upstream: these nine instances contain zero tracks and no named
# electrical nets. ADSR1_FRONT and ADSR2_FRONT are NOT decorative fronts.
MECHANICAL_IDS = frozenset({"VCF_FRONT","MIX_FRONT","LFO_FRONT","MULT_FRONT",
                           "ATT1_FRONT","ATT2_FRONT","SEQ_FRONT","SCOPE_FRONT","RING_FRONT"})
ELECTRONIC_SOURCES = [(i,p) for i,p in SOURCES if i not in MECHANICAL_IDS]
FACADE_SOURCES = [(i,p) for i,p in SOURCES if i in MECHANICAL_IDS]
assert len(ELECTRONIC_SOURCES)==16 and len(FACADE_SOURCES)==9
# Keep the historical IDs for compatibility with the V3 diagnostics.
# Quantities are MODULES, not physical PCBs: ADSR always includes both halves.
ORDER_QUANTITY = 5
MODULES = {
    "VCO": ("VCO1",),
    "VCF": ("VCF_MAIN",),
    "ADSR": ("ADSR1_BACK","ADSR1_FRONT"),
    "VCA": ("VCA",),
    "MIXER": ("MIX_MAIN",),
    "LFO": ("LFO_MAIN",),
    "MULTIPLE": ("MULT_MAIN",),
    "ATTENUATEUR": ("ATT1_MAIN",),
    "BABY8": ("SEQ_MAIN",),
    "SCOPE": ("SCOPE_MAIN",),
    "RINGFOLDER": ("RING_MAIN",),
    "LINE": ("LINE",),
}
CORE = tuple(MODULES)[:8]
SPECIAL = tuple(MODULES)[8:]
PRESETS = {
    "stock": dict.fromkeys(MODULES,1),
    "essentiels": dict.fromkeys(CORE,1),
    "specialises": dict.fromkeys(SPECIAL,1),
    "historique": {**dict.fromkeys(MODULES,1),"VCO":2,"ADSR":2,"ATTENUATEUR":2},
}
SOURCE_MAP = dict(SOURCES)
SOURCE_MAP["LINE"] = None  # Generated PCB, never an input path.
def panel_selection(preset="stock",config=None,facades=False):
    """Pure selection shared by PCB and schematic generation."""
    if facades:
        if config or preset!="stock":
            raise ValueError("--facades is separate from electronic configurations")
        return {"name":"FACADES","kind":"facades","modules":{},
                "boards":[(i,p) for i,p in FACADE_SOURCES if i!="ATT2_FRONT"]}
    if config:
        if preset!="stock": raise ValueError("Choose --config OR --preset")
        obj=json.loads(Path(config).read_text(encoding="utf-8-sig"))
        if set(obj)!={"name","modules"}: raise ValueError("Config needs name and modules")
        name=obj["name"]
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}",name):
            raise ValueError("Invalid configuration name")
        quantities=obj["modules"]
    else:
        name={"stock":"P00_STOCK","essentiels":"P01_ESSENTIELS",
              "specialises":"P02_SPECIALISES","historique":"ELECTRONIQUE"}[preset]
        quantities=PRESETS[preset]
    if not isinstance(quantities,dict) or not quantities or set(quantities)-set(MODULES):
        raise ValueError("Unknown or empty module selection")
    if any(type(q) is not int or not 1<=q<=20 for q in quantities.values()):
        raise ValueError("Module quantities must be integers between 1 and 20")
    boards=[]
    normalized={}
    for module,base_ids in MODULES.items():
        qty=quantities.get(module,0)
        if not qty: continue
        normalized[module]=qty
        for instance in range(1,qty+1):
            for base in base_ids:
                if module=="VCO": ident=f"VCO{instance}"
                elif module=="ADSR": ident=f"ADSR{instance}_"+base.split("_",1)[1]
                elif module=="ATTENUATEUR": ident=f"ATT{instance}_MAIN"
                else: ident=base if instance==1 else f"{base}_{instance}"
                boards.append((ident,SOURCE_MAP[base]))
    if len(boards)>60 or len({i for i,_ in boards})!=len(boards):
        raise ValueError("Too many boards or duplicate identifiers")
    return {"name":name.upper(),"kind":"electronics","modules":normalized,"boards":boards}

def order_inventory(selection):
    modules=selection["modules"]
    boards=selection["boards"]
    return {"configuration":selection["name"],"kind":selection["kind"],
            "order_quantity":ORDER_QUANTITY,"pcb_per_panel":len(boards),
            "pcb_per_order":len(boards)*ORDER_QUANTITY,
            "modules_per_panel":sum(modules.values()),
            "modules_per_order":sum(modules.values())*ORDER_QUANTITY,
            "modules":[{"module":m,"per_panel":q,"per_order":q*ORDER_QUANTITY,
                        "pcb_per_panel":q*len(MODULES[m])} for m,q in modules.items()],
            "boards":[{"id":i,"source":p,"ref_suffix":"_"+str(n),
                       "per_order":ORDER_QUANTITY} for n,(i,p) in enumerate(boards,1)]}

def write_order(out,selection):
    import csv
    info=order_inventory(selection)
    (out/"commande.json").write_text(json.dumps(info,indent=2),encoding="utf-8")
    with (out/"stock_modules.csv").open("w",encoding="utf-8-sig",newline="") as file:
        w=csv.writer(file,delimiter=";")
        w.writerow(["Module","Modules par panneau","Modules pour 5 panneaux","PCB par panneau","PCB pour 5 panneaux"])
        for m in info["modules"]:
            w.writerow([m["module"],m["per_panel"],m["per_order"],m["pcb_per_panel"],m["pcb_per_panel"]*ORDER_QUANTITY])
        if selection["kind"]=="facades":
            for b in info["boards"]: w.writerow([b["id"],0,0,1,ORDER_QUANTITY])
        w.writerow(["TOTAL",info["modules_per_panel"],info["modules_per_order"],info["pcb_per_panel"],info["pcb_per_order"]])
    return info
M = 1000000
def mm(x): return int(round(x * M))
def point(x, y): return p.VECTOR2I(mm(x), mm(y))

def legacy_inventory(path):
    # KiCad 5 files in the selected CATs import use two-space root indentation.
    # Do not count footprint-local keepouts, pads or graphics as root objects.
    src=path.read_text(encoding="utf-8-sig")
    version=re.search(r"\(version\s+(\d+)\)",src)
    if not version or int(version.group(1))!=20171130:
        return None
    tags=re.findall(r"(?m)^  \((module|segment|via|zone)\s",src)
    return [tags.count("module"),tags.count("segment")+tags.count("via"),tags.count("zone")]

def migrate_legacy(source, ident, out, probe_dir, legacy_python):
    expected=legacy_inventory(source)
    if expected is None:
        return None
    step("Migration KiCad 5 : "+ident+" ; inventaire original "+str(expected))
    attempts=out/"migration"/ident
    attempts.mkdir(parents=True,exist_ok=True)
    cli=Path(sys.executable).parent/"kicad-cli.exe"
    if not cli.is_file():
        cli=shutil.which("kicad-cli")
    def copy_source(mode, project):
        folder=attempts/mode; folder.mkdir()
        target=folder/source.name
        shutil.copy2(source,target)
        if project:
            for ext in (".pro",".kicad_pro",".kicad_dru"):
                side=source.with_suffix(ext)
                if side.is_file(): shutil.copy2(side,target.with_suffix(ext))
        return target
    def validate(target, mode):
        data=probe_dir/(ident+"_"+mode+".json")
        if not run_probe("--probe-board",[target,data],probe_dir/(ident+"_"+mode+".log")):
            return None
        if not data.is_file(): return None
        meta=json.loads(data.read_text(encoding="utf-8"))
        if meta["count"]!=expected:
            step("REJET migration : inventaire different "+str(meta["count"]))
            return None
        step("Migration chargeable "+ident+" ("+mode+") ; inventaire conserve")
        return target,meta,mode
    # Native CLI conversion avoids the Python SWIG loading path. Copy the
    # project alongside the board, preserving originals and old design rules.
    if cli:
        for mode,project in (("cli_board_only",False),("cli_project",True)):
            target=copy_source(mode,project)
            log=probe_dir/(ident+"_"+mode+"_upgrade.log")
            step("Tentative kicad-cli pcb upgrade : "+mode)
            with log.open("w",encoding="utf-8") as file:
                try:
                    r=subprocess.run([str(cli),"pcb","upgrade","--force",str(target)],
                       stdout=file,stderr=subprocess.STDOUT,timeout=120)
                except subprocess.TimeoutExpired:
                    step("Timeout migration CLI"); continue
            if r.returncode:
                step("CLI upgrade echec : "+exit_description(r.returncode)); continue
            # A successful command must actually have rewritten the legacy format.
            if legacy_inventory(target) is not None:
                step("CLI n'a pas converti le format"); continue
            result=validate(target,mode)
            if result: return result
    # Legacy project migration is another possible trigger. Try a copy
    # containing ONLY the original PCB, retaining all copper and embedded nets.
    target=copy_source("board_only",False)
    result=validate(target,"board_only")
    if result:
        step("ATTENTION : ancien fichier projet non repris ; regles a verifier")
        return result
    # Optional older KiCad bridge, no KiKit required in that interpreter.
    if legacy_python:
        target=copy_source("kicad9",True)
        log=probe_dir/(ident+"_kicad9_upgrade.log")
        step("Tentative migration par KiCad 9")
        with log.open("w",encoding="utf-8") as file:
            try:
                env=os.environ.copy()
                env["PATH"]=str(Path(legacy_python).parent)+os.pathsep+env.get("PATH","")
                env.pop("PYTHONHOME",None); env.pop("PYTHONPATH",None)
                r=subprocess.run([str(legacy_python),"-u","-X","faulthandler",str(Path(__file__).resolve()),
                    "--legacy-save",str(target)],env=env,stdout=file,stderr=subprocess.STDOUT,timeout=120)
            except subprocess.TimeoutExpired:
                return None
        if not r.returncode and legacy_inventory(target) is None:
            result=validate(target,"kicad9")
            if result: return result
        step("Migration KiCad 9 en echec ; voir "+str(log))
    return None

def footprint_root():
    candidates = [os.environ.get("KICAD10_FOOTPRINT_DIR"),
                  os.environ.get("KICAD9_FOOTPRINT_DIR"),
                  os.environ.get("KICAD_FOOTPRINT_DIR"),
                  str(Path(sys.executable).resolve().parent.parent / "share/kicad/footprints"),
                  str(Path(sys.executable).resolve().parent.parent.parent / "share/kicad/footprints"),
                  r"C:\Program Files\KiCad\10.0\share\kicad\footprints",
                  r"C:\Program Files\KiCad\9.0\share\kicad\footprints",
                  "/usr/share/kicad/footprints"]
    for c in candidates:
        if c and (Path(c) / "Resistor_THT.pretty").is_dir():
            return Path(c)
    raise RuntimeError("Set KICAD9_FOOTPRINT_DIR to the standard KiCad footprint directory")

def make_line(path):
    """New passive dual line attenuator, wired according to R02/modules/NS03_LINE/NETS.csv.
    10k series and 1k shunt, 1x2 headers to external TS jacks. No headphone driver.
    Candidate only: check schematic parity and bench-test before release.
    """
    b = p.BOARD()
    b.SetCopperLayerCount(2)
    b.GetDesignSettings().SetBoardThickness(mm(1.6))
    root = footprint_root()
    nets = {}
    for n in ("GND", "IN1", "LINE1", "IN2", "LINE2"):
        net = p.NETINFO_ITEM(b, n)
        b.Add(net)
        nets[n] = net
    def add(ref, value, lib, name, x, y, nn):
        f = p.FootprintLoad(str(root / (lib + ".pretty")), name)
        if f is None: raise RuntimeError("Cannot load footprint " + name)
        f.SetReference(ref)
        f.SetValue(value)
        f.SetPosition(point(x, y))
        b.Add(f)
        pads = {pad.GetNumber(): pad for pad in f.Pads()}
        for number, net in zip(("1", "2"), nn):
            pads[number].SetNet(nets[net])
        return pads
    def xy(pad):
        q = pad.GetPosition()
        return (q.x / M, q.y / M)
    def route(net, layer, pts):
        for a, z in zip(pts, pts[1:]):
            if a == z: continue
            t = p.PCB_TRACK(b)
            t.SetStart(point(*a)); t.SetEnd(point(*z))
            t.SetWidth(mm(0.35)); t.SetLayer(layer); t.SetNet(nets[net])
            b.Add(t)
    grounds = []
    for i, y in ((1, 10), (2, 27)):
        a = 2*i - 1
        z = 2*i
        j1 = add(f"J{a}", f"IN {i}", "Connector_PinHeader_2.54mm",
                 "PinHeader_1x02_P2.54mm_Vertical", 5, y, (f"IN{i}", "GND"))
        j2 = add(f"J{z}", f"LINE {i}", "Connector_PinHeader_2.54mm",
                 "PinHeader_1x02_P2.54mm_Vertical", 35, y, (f"LINE{i}", "GND"))
        r1 = add(f"R{a}", "10k", "Resistor_THT",
                 "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 11, y, (f"IN{i}", f"LINE{i}"))
        r2 = add(f"R{z}", "1k", "Resistor_THT",
                 "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 23, y, (f"LINE{i}", "GND"))
        route(f"IN{i}", p.F_Cu, [xy(j1["1"]), xy(r1["1"])])
        route(f"LINE{i}", p.F_Cu, [xy(r1["2"]), xy(r2["1"])])
        route(f"LINE{i}", p.F_Cu, [xy(r2["1"]), (23,y-3), (35,y-3), xy(j2["1"])])
        for pad in (j1["2"], r2["2"], j2["2"]):
            x, yy = xy(pad)
            route("GND", p.B_Cu, [(x,yy),(x,y+5)])
        route("GND", p.B_Cu, [(5,y+5),(35,y+5)])
        grounds.append((5,y+5))
    route("GND", p.B_Cu, [grounds[0], (2.5, grounds[0][1]), (2.5, grounds[1][1]), grounds[1]])
    for a,z in zip([(0,0),(40,0),(40,40),(0,40)], [(40,0),(40,40),(0,40),(0,0)]):
        edge = p.PCB_SHAPE(b)
        edge.SetShape(p.SHAPE_T_SEGMENT); edge.SetLayer(p.Edge_Cuts)
        edge.SetStart(point(*a)); edge.SetEnd(point(*z)); edge.SetWidth(mm(0.05))
        b.Add(edge)
    p.SaveBoard(str(path),b)

def count(b):
    return (len(list(b.GetFootprints())),len(list(b.GetTracks())),len(list(b.Zones())))

def pack(items,width,rail,gap):
    """Best-fit decreasing height shelves; keep board orientation unchanged."""
    rows=[]
    for item in sorted(items,key=lambda q:(-q["h"],-q["w"],q["id"])):
        w,h=item["w"],item["h"]
        fits=[r for r in rows if r["used"]+gap+w <= width-2*rail]
        if fits:
            r=min(fits,key=lambda r:width-2*rail-r["used"]-gap-w)
        else:
            if w > width-2*rail: raise RuntimeError("Panel width too small")
            r={"used":-gap,"h":h,"items":[]}; rows.append(r)
        item["x"]=rail+r["used"]+gap
        r["used"]+=gap+w
        r["items"].append(item)
    y=rail
    for r in rows:
        for i in r["items"]:
            i["y"]=y+(r["h"]-i["h"])//2
        y+=r["h"]+gap
    return max(r["used"] for r in rows)+2*rail,y-gap+rail

def append_tabs(panel, shapes, outer, moat):
    # Waste is separated from each PCB by a routed moat. Its internal
    # cutouts are preserved by subtracting the entire filled exterior.
    waste=outer.difference(unary_union([Polygon(s.exterior).buffer(moat,join_style=2) for s in shapes]))
    if waste.geom_type!="Polygon" or not waste.is_valid:
        raise RuntimeError("Waste skeleton disconnected; revise packing")
    panel.appendSubstrate(waste)
    tabs=[]; cuts=[]
    width=mm(3.0); overlap=mm(0.25)
    for poly in shapes:
        x0,y0,x1,y1=poly.bounds
        for side in ("left","right"):
            segments=[]
            for a,b in zip(list(poly.exterior.coords),list(poly.exterior.coords)[1:]):
                x=(a[0]+b[0])/2
                if abs(a[0]-b[0]) > mm(0.005): continue
                if abs(x-(x0 if side=="left" else x1)) > mm(0.02): continue
                lo,hi=sorted((a[1],b[1]))
                if hi-lo >= width+mm(1): segments.append((lo,hi,x))
            if not segments: raise RuntimeError("No straight tab edge: "+str(poly.bounds))
            for frac in (0.25,0.75):
                target=y0+(y1-y0)*frac
                lo,hi,x=min(segments,key=lambda t:abs((t[0]+t[1])/2-target))
                cy=max(lo+width/2+mm(0.5),min(hi-width/2-mm(0.5),target))
                a,b=cy-width/2,cy+width/2
                if side=="left":
                    tab=box(x-moat-overlap,a,x+overlap,b)
                    cut=LineString([(x,a+mm(0.2)),(x,b-mm(0.2))])
                else:
                    tab=box(x-overlap,a,x+moat+overlap,b)
                    cut=LineString([(x,b-mm(0.2)),(x,a+mm(0.2))])
                if tab.intersection(waste).area < mm(0.1)*width:
                    raise RuntimeError("Tab does not connect to waste")
                if any(tab.intersection(t).area>0 for t in tabs):
                    raise RuntimeError("Overlapping tabs; revise placements")
                tabs.append(tab); cuts.append(cut)
    for tab in tabs: panel.appendSubstrate(tab)
    geom=panel.boardSubstrate.substrates
    if geom.geom_type!="Polygon" or not geom.is_valid:
        raise RuntimeError("Panel substrate not one valid connected polygon")
    # DRC v2: 78 hole-clearance errors involving mousebites. Offset
    # towards waste by 0.90 mm, leaving nominal 0.65 mm to the PCB
    # outline from the drill edge. Retain the hole diameter and pitch.
    # This leaves a small breakaway nub, to be filed after separation.
    panel.makeMouseBites(cuts,diameter=mm(0.5),spacing=mm(0.8),offset=mm(0.9),prolongation=0)
    return len(cuts)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--width",type=float,default=300,help="Maximum panel width in mm")
    ap.add_argument("--out",type=Path,help="New output directory (default: build_<configuration>)")
    ap.add_argument("--preset",choices=PRESETS,default="stock")
    ap.add_argument("--config",type=Path,help="Custom module quantities JSON")
    ap.add_argument("--plan-only",action="store_true",help="Print order inventory, no KiCad required")
    ap.add_argument("--facades",action="store_true",help="Generate one of each of the eight distinct decorative fronts")
    ap.add_argument("--worker",action="store_true",help=argparse.SUPPRESS)
    ap.add_argument("--legacy-python",type=Path,help="Optional KiCad 9 bundled python.exe for legacy migration")
    args=ap.parse_args()
    try:
        selection=panel_selection(args.preset,args.config,args.facades)
    except (ValueError,OSError) as exc: ap.error(str(exc))
    if args.plan_only:
        print(json.dumps(order_inventory(selection),indent=2))
        return 0
    mode=selection["name"]
    out=(args.out or HERE/("build_"+mode.lower())).resolve()
    out.mkdir(parents=True,exist_ok=True)
    if args.width<100: raise RuntimeError("Width too small")
    panelpath=out/f"NicoSynth_R03_{mode}_2L_MOUSEBITES_NON_QUALIFIE.kicad_pcb"
    report=out/"rapport.json"
    if panelpath.exists() or report.exists():
        raise RuntimeError("Use a new empty --out directory (no stale or overwritten outputs)")
    if not args.worker:
        logfile=out/"generation.log"
        if logfile.exists():
            raise RuntimeError("Use a new --out directory to preserve previous diagnostics")
        with logfile.open("w",encoding="utf-8") as log:
            command=child_command("--worker","--width",args.width,"--out",out)
            if args.legacy_python: command+=["--legacy-python",str(args.legacy_python.resolve())]
            if args.facades: command+=["--facades"]
            if args.config: command+=["--config",str(args.config.resolve())]
            else: command+=["--preset",args.preset]
            proc=subprocess.Popen(command,
                stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf-8",errors="replace",bufsize=1)
            for row in proc.stdout:
                log.write(row); log.flush()
                print(row.rstrip(),flush=True)
            rc=proc.wait()
            status="Processus termine : "+exit_description(rc)
            log.write(status+"\n"); log.flush()
        step(status)
        step("Journal : "+str(logfile))
        if rc not in (0,2):
            step("Arret inattendu : consulter la derniere operation [R03] et les journaux probes.")
            return 1
        if not panelpath.is_file() or not report.is_file():
            step("Sorties incompletes : panneau NON genere.")
            return 1
        return rc
    step("Initialisation native")
    native_init()
    step("Python : "+sys.executable)
    step("pcbnew : "+str(p.Version()))
    version=importlib.metadata.version("kikit")
    step("KiKit : "+version)
    if tuple(map(int,re.findall(r"\d+",version)[:2])) < (1,8):
        raise RuntimeError("KiKit >= 1.8 requis pour KiCad 9/10. python -m pip install --upgrade kikit")
    probe_dir=out/"probes"; probe_dir.mkdir(exist_ok=True)
    step("Mode "+mode)
    inventory=write_order(out,selection)
    selected_sources=list(selection["boards"])
    if any(source is None for _,source in selected_sources):
        line=out/"NS03_LINE_CANDIDAT.kicad_pcb"
        step("Generation NS03 isolee")
        if not run_probe("--make-line",[line],probe_dir/"NS03_GENERATION.log"):
            raise RuntimeError("NS03 generation failed")
        selected_sources=[(i,str(line) if source is None else source) for i,source in selected_sources]
    items=[]; cache={}; failures=[]; migrations=[]; selection_failures=[]
    legacy_python=args.legacy_python
    if legacy_python is None:
        candidate=Path(r"C:\Program Files\KiCad\9.0\bin\python.exe")
        if candidate.is_file() and candidate.resolve()!=Path(sys.executable).resolve(): legacy_python=candidate
    for ident,source in selected_sources:
        path=(R02/source).resolve()
        step("PREFLIGHT "+ident+" : "+str(path))
        if not path.is_file(): raise FileNotFoundError(path)
        if path not in cache:
            result=probe_dir/(ident+".json")
            ok=run_probe("--probe-board",[path,result],probe_dir/(ident+".log"))
            if not ok or not result.is_file():
                recovered=migrate_legacy(path,ident,out,probe_dir,legacy_python)
                if recovered:
                    migrated,metadata,migration_mode=recovered
                    cache[path]=(migrated,metadata)
                    migrations.append({"id":ident,"source":source,"copy":str(migrated),"mode":migration_mode,
                      "project_rules_need_review":True})
                else:
                    cache[path]=None
            else:
                cache[path]=(path,json.loads(result.read_text(encoding="utf-8")))
        entry=cache[path]
        if entry is None:
            failures.append(ident); continue
        effective_path,metadata=entry
        if metadata["count"]!=metadata["selected_count"]:
            message=(f"{ident}: total {metadata['count']} vs selection KiKit {metadata['selected_count']}"
                     f"; empreintes exclues {metadata['excluded_refs']}")
            selection_failures.append(message)
            step("REJET INTEGRITE "+message)
        if args.facades and (metadata["count"][1]!=0 or metadata["connected_pads"]!=0):
            message=ident+": facade contenant des connexions electriques; classification a revoir"
            selection_failures.append(message)
            step("REJET CLASSIFICATION "+message)
        if not args.facades and metadata["count"][1]==0:
            message=ident+": aucune piste/via sur une carte electronique"
            selection_failures.append(message)
            step("REJET ROUTAGE "+message)
        step(f"OK {ident} : {metadata['w']/M:.2f} x {metadata['h']/M:.2f} mm")
        items.append({"id":ident,"source":source,"path":effective_path,**metadata})
    (out/"migration.json").write_text(json.dumps({"migrations":migrations,"failures":failures,"selection_failures":selection_failures},indent=2),encoding="utf-8")
    if selection_failures:
        raise RuntimeError("Preflight integrite/routage: "+" | ".join(selection_failures))
    if failures:
        raise RuntimeError("PCB en echec de chargement : "+", ".join(failures))
    if len(items)!=len(selection["boards"]):
        raise RuntimeError("Unexpected panel inventory")
    step("PREFLIGHT OK : "+str(len(items))+" PCB "+mode)
    rail,gap,moat=mm(7),mm(7),mm(2.5)
    # Search deterministic shelf widths rather than wasting a third row on LINE.
    # Preserve the already tested historical layout for explicit reproduction.
    if args.preset=="historique" and not args.config:
        w,h=pack(items,mm(args.width),rail,gap)
    else:
        min_width=max(100,(max(i["w"] for i in items)+2*rail+M-1)//M)
        candidates=[]
        for width in sorted(set([mm(args.width)]+[mm(x) for x in range(min_width,int(args.width)+1)])):
            trial=[dict(i) for i in items]
            try: tw,th=pack(trial,width,rail,gap)
            except RuntimeError: continue
            candidates.append((tw*th,max(tw,th),tw,th,trial))
        if not candidates: raise RuntimeError("Panel width too small")
        _,_,w,h,items=min(candidates,key=lambda x:x[:4])
    step("Placement calcule : %.2f x %.2f mm"%(w/M,h/M))
    panel=Panel(str(panelpath)); shapes=[]
    for index,i in enumerate(items,1):
        step(f"ASSEMBLAGE {index}/{len(items)} : {i['id']}")
        before=count(panel.board)
        panel.appendBoard(str(i["path"]),p.VECTOR2I(i["x"]+mm(20),i["y"]+mm(20)),
            origin=Origin.TopLeft,tolerance=mm(5),inheritDrc=False,
            interpretAnnotations=False,refRenamer=lambda n,r:f"{r}_{n+1}",bakeRef=True)
        step("Import termine "+i["id"]+" ; controle integrite")
        after=count(panel.board)
        if tuple(a-b for a,b in zip(after,before))!=tuple(i["count"]):
            raise RuntimeError(f"Item count mismatch {i['id']}: {before}, {after}, {i['count']}")
        geom=panel.substrates[-1].substrates
        if geom.geom_type!="Polygon" or not geom.is_valid:
            raise RuntimeError("Invalid source geometry: "+i["id"])
        shapes.append(geom)
    outer=box(mm(20),mm(20),mm(20)+w,mm(20)+h)
    for i,s in enumerate(shapes):
        if not outer.contains(s.buffer(moat)):
            raise RuntimeError("Board touches frame: "+items[i]["id"])
        for t in shapes[:i]:
            if s.distance(t) < 2*moat+mm(0.5):
                raise RuntimeError("Insufficient clearance between boards")
    step("Creation des ponts et mousebites")
    tabs=append_tabs(panel,shapes,outer,moat)
    step("Trous outillage")
    panel.addCornerTooling(4,mm(3.5),mm(3.5),mm(3))
    # KiKit 1.8.1 transferProjectSettings rejects multiple distinct source
    # projects. Do not select one arbitrarily or suppress DRC violations.
    # Archive all source project files for subsequent independent review.
    archive=out/"regles_sources"; archive.mkdir()
    rule_inventory=[]
    for i in items:
        original=(R02/i["source"]).resolve()
        folder=archive/i["id"]; folder.mkdir()
        entry={"id":i["id"],"original":str(original),"effective":str(i["path"]),"files":[]}
        for label,source in (("original",original),("effective",i["path"])):
            for ext in (".pro",".kicad_pro",".kicad_dru"):
                side=source.with_suffix(ext)
                if side.is_file():
                    dest=folder/(label+ext)
                    shutil.copy2(side,dest)
                    entry["files"].append(str(dest.relative_to(out)))
        rule_inventory.append(entry)
    (archive/"inventaire.json").write_text(json.dumps(rule_inventory,indent=2),encoding="utf-8")
    if panel.sourcePaths:
        raise RuntimeError("Unexpected KiKit inherited project paths")
    step("Sauvegarde panneau : projet autonome, regles sources archivees")
    try:
        # Refill all source copper zones with the current KiCad engine.
        # KiKit first uses individual board outlines, not only the outer frame.
        panel.save(refillAllZones=True)
    except Exception:
        if panelpath.exists():
            panelpath.rename(panelpath.with_name("INCOMPLET_"+panelpath.name))
        raise
    step("Panneau sauvegarde ; DRC")
    info={"status":"NON_QUALIFIE","mode":mode,"width_mm":w/M,"height_mm":h/M,"boards":len(items),
          "order":inventory,
          "excluded_by_design":[i for i,_ in (ELECTRONIC_SOURCES if args.facades else FACADE_SOURCES)],
          "migrations":migrations,"tabs":tabs,"hole_diameter_mm":0.5,"hole_pitch_target_mm":0.8,
          "mousebite_offset_toward_waste_mm":0.9,"refill_all_zones":True,
          "items":[{"id":i["id"],"source":i["source"],"width_mm":i["w"]/M,
                    "height_mm":i["h"]/M,"x_mm":i["x"]/M,"y_mm":i["y"]/M,
                    "ref_suffix":"_"+str(n)} for n,i in enumerate(items,1)],
          "project_rule_policy":"Independent panel project; full source project DRC rules not merged",
          "source_rules_archive":"regles_sources/inventaire.json",
          "drc":"NOT_RUN","release_blockers":["Review original DRC rules individually; panel defaults do not replace them","AS3340 footprint/schematic parity",
            "source ERC/DRC and mechanical fit","Vactrol VCF functional and mechanical verification","legacy migration net, copper and design rule parity","NS03_LINE schematic parity and electrical test",
            "mousebite clearance and strength","firmware/calibration","manufacturer approval"]}
    bundled_cli=Path(sys.executable).parent/"kicad-cli.exe"
    cli=str(bundled_cli) if bundled_cli.is_file() else shutil.which("kicad-cli")
    if cli:
        # Keep the original per-board comparison reports: these run on the
        # effective sources, before panel-only geometry is added. Converted
        # sources may lack original project settings; record that explicitly.
        source_drc=out/"DRC_SOURCES"; source_drc.mkdir()
        checked={}
        for i in items:
            source=i["path"]
            if source not in checked:
                dest=source_drc/(i["id"]+".txt")
                step("DRC source "+i["id"])
                try:
                    sr=subprocess.run([cli,"pcb","drc","--exit-code-violations","-o",str(dest),str(source)],
                        capture_output=True,text=True,errors="replace",timeout=180)
                    (source_drc/(i["id"]+"_console.txt")).write_text(sr.stdout+"\n"+sr.stderr,encoding="utf-8")
                    checked[source]={"exit_code":sr.returncode,"report":str(dest.relative_to(out)) if dest.is_file() else None,
                      "effective_project_present":source.with_suffix(".kicad_pro").is_file()}
                except subprocess.TimeoutExpired:
                    checked[source]={"exit_code":None,"report":None,"error":"timeout"}
            i["source_drc"]=checked[source]
        info["source_drc"]=[{"id":i["id"],**i["source_drc"]} for i in items]
        step("DRC panneau final")
        r=subprocess.run([cli,"pcb","drc","--exit-code-violations","-o",str(out/"DRC_PANEL.txt"),str(panelpath)],
                         capture_output=True,text=True,errors="replace")
        info["drc"]="PASS" if r.returncode==0 else "FAIL_OR_ERROR"
        info["drc_exit_code"]=r.returncode
        drc_file=out/"DRC_PANEL.txt"
        if drc_file.is_file():
            from collections import Counter
            raw=drc_file.read_text(encoding="utf-8-sig",errors="replace")
            blocks=re.split(r"(?m)^\[([^\]]+)\]: ",raw)
            types=Counter(); severities=Counter(); mousebites=Counter()
            for kind,body in zip(blocks[1::2],blocks[2::2]):
                types[kind]+=1
                severity=re.search(r"; (error|warning)\b",body)
                if severity: severities[severity.group(1)]+=1
                if "KiKit_MB_" in body: mousebites[kind]+=1
            info["drc_summary"]={"types":dict(types),"severity":dict(severities),"mousebite_related":dict(mousebites)}
        (out/"DRC_console.txt").write_text(r.stdout+"\n"+r.stderr,encoding="utf-8")
    report.write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({k:v for k,v in info.items() if k!="items"},indent=2))
    print("Candidate only:",panelpath)
    return 0 if info["drc"]=="PASS" else 2

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--legacy-save":
        faulthandler.enable()
        import pcbnew as old
        step("Interpreteur de migration : "+str(old.Version()))
        if not str(old.Version()).startswith("9."):
            raise RuntimeError("Le pont doit utiliser KiCad 9")
        target=Path(sys.argv[2])
        board=old.LoadBoard(str(target))
        if board is None: raise RuntimeError("Legacy LoadBoard failed")
        if not old.SaveBoard(str(target),board): raise RuntimeError("Legacy SaveBoard failed")
        step("Migration sauvegardee")
        sys.stdout.flush(); sys.stderr.flush(); os._exit(0)
    if len(sys.argv)>1 and sys.argv[1] in ("--probe-board","--make-line"):
        step("Initialisation du processus isole "+sys.argv[1])
        native_init()
        if sys.argv[1]=="--make-line":
            make_line(Path(sys.argv[2]))
            step("NS03 sauvegarde")
        else:
            path=Path(sys.argv[2])
            step("LoadBoard "+str(path))
            b=p.LoadBoard(str(path))
            if b is None: raise RuntimeError("LoadBoard returned no board")
            step("Controle stackup")
            if b.GetCopperLayerCount()!=2 or abs(b.GetDesignSettings().GetBoardThickness()-mm(1.6))>mm(0.001):
                raise RuntimeError("Stackup incompatible: "+str(path))
            step("Contour")
            bb=findBoardBoundingBox(b)
            step("Inventaire")
            # Match KiKit 1.8.1 appendBoard selection BEFORE starting the assembly.
            # Do not silently enlarge tolerance or omit any off-board objects.
            from kikit.panelize import expandRect, collectEdges, collectFootprints, collectItems, collectZones
            from kikit.defs import Layer
            edge_width=max((e.GetWidth() for e in collectEdges(b,Layer.Edge_Cuts)),default=0)
            area=expandRect(bb,mm(5)+edge_width)
            selected_fp=collectFootprints(b.GetFootprints(),area)
            selected_tracks=collectItems(b.GetTracks(),area)
            selected_zones=collectZones(b.Zones(),area)
            refs={fp.GetReference() for fp in selected_fp}
            result={"w":bb.GetWidth(),"h":bb.GetHeight(),"count":count(b),
                    "connected_pads":sum(1 for fp in b.GetFootprints() for pad in fp.Pads() if pad.GetNetCode()>0),
                    "selected_count":[len(selected_fp),len(selected_tracks),len(selected_zones)],
                    "excluded_refs":[fp.GetReference() for fp in b.GetFootprints() if fp.GetReference() not in refs]}
            Path(sys.argv[3]).write_text(json.dumps(result),encoding="utf-8")
            step("Sonde terminee")
        # Child has finished all writes; avoid repeated native teardown of
        # wx/pcbnew global state. Never suppress errors during board loading.
        sys.stdout.flush(); sys.stderr.flush(); os._exit(0)
    sys.exit(main())
