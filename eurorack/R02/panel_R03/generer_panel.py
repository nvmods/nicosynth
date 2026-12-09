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

# Fronts are intentionally retained, even if they are mechanical only.
SOURCES = [
    ("VCO1", "modules/OSC_AS3340/3340_vco.kicad_pcb"),
    ("VCO2", "modules/OSC_AS3340/3340_vco.kicad_pcb"),
    ("VCF", cats("HAGIWO/VCF Diode Ladder Filter", "Main", "VCF Diode Ladder Filter")),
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
M = 1000000
def mm(x): return int(round(x * M))
def point(x, y): return p.VECTOR2I(mm(x), mm(y))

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
    """New passive dual line attenuator, wired according to R01 NS03_LINE/NETS.csv.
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
    # Positive left offset is toward waste on both sides; no V-cuts.
    panel.makeMouseBites(cuts,diameter=mm(0.5),spacing=mm(0.8),offset=mm(0.15),prolongation=0)
    return len(cuts)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--width",type=float,default=300,help="Maximum panel width in mm")
    ap.add_argument("--out",type=Path,default=HERE/"build")
    ap.add_argument("--worker",action="store_true",help=argparse.SUPPRESS)
    args=ap.parse_args()
    out=args.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    if args.width<100: raise RuntimeError("Width too small")
    panelpath=out/"NicoSynth_R03_COMPLET_2L_MOUSEBITES_NON_QUALIFIE.kicad_pcb"
    report=out/"rapport.json"
    if panelpath.exists() or report.exists():
        raise RuntimeError("Use a new empty --out directory (no stale or overwritten outputs)")
    if not args.worker:
        logfile=out/"generation.log"
        if logfile.exists():
            raise RuntimeError("Use a new --out directory to preserve previous diagnostics")
        with logfile.open("w",encoding="utf-8") as log:
            proc=subprocess.Popen(child_command("--worker","--width",args.width,"--out",out),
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
    line=out/"NS03_LINE_CANDIDAT.kicad_pcb"
    step("Generation NS03 isolee")
    if not run_probe("--make-line",[line],probe_dir/"NS03_GENERATION.log"):
        raise RuntimeError("NS03 generation failed")
    items=[]; cache={}; failures=[]
    for ident,source in SOURCES+[("LINE",str(line))]:
        path=(R02/source).resolve()
        step("PREFLIGHT "+ident+" : "+str(path))
        if not path.is_file(): raise FileNotFoundError(path)
        if path not in cache:
            result=probe_dir/(ident+".json")
            ok=run_probe("--probe-board",[path,result],probe_dir/(ident+".log"))
            if not ok or not result.is_file():
                cache[path]=None
            else:
                cache[path]=json.loads(result.read_text(encoding="utf-8"))
        metadata=cache[path]
        if metadata is None:
            failures.append(ident); continue
        step(f"OK {ident} : {metadata['w']/M:.2f} x {metadata['h']/M:.2f} mm")
        items.append({"id":ident,"source":source,"path":path,**metadata})
    if failures:
        raise RuntimeError("PCB en echec de chargement : "+", ".join(failures))
    step("PREFLIGHT OK : "+str(len(items))+" PCB")
    rail,gap,moat=mm(7),mm(7),mm(2.5)
    w,h=pack(items,mm(args.width),rail,gap)
    step("Placement calcule : %.2f x %.2f mm"%(w/M,h/M))
    panel=Panel(str(panelpath)); shapes=[]
    for index,i in enumerate(items,1):
        step(f"ASSEMBLAGE {index}/{len(items)} : {i['id']}")
        before=count(panel.board)
        panel.appendBoard(str(i["path"]),p.VECTOR2I(i["x"]+mm(20),i["y"]+mm(20)),
            origin=Origin.TopLeft,tolerance=mm(5),inheritDrc=True,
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
    step("Sauvegarde panneau")
    panel.save()
    step("Panneau sauvegarde ; DRC")
    info={"status":"NON_QUALIFIE","width_mm":w/M,"height_mm":h/M,"boards":len(items),
          "tabs":tabs,"hole_diameter_mm":0.5,"hole_pitch_target_mm":0.8,
          "items":[{"id":i["id"],"source":i["source"],"width_mm":i["w"]/M,
                    "height_mm":i["h"]/M,"x_mm":i["x"]/M,"y_mm":i["y"]/M} for i in items],
          "drc":"NOT_RUN","release_blockers":["AS3340 footprint/schematic parity",
            "source ERC/DRC and mechanical fit","NS03_LINE schematic parity and electrical test",
            "mousebite clearance and strength","firmware/calibration","manufacturer approval"]}
    cli=shutil.which("kicad-cli")
    if cli:
        r=subprocess.run([cli,"pcb","drc","--exit-code-violations","-o",str(out/"DRC_PANEL.txt"),str(panelpath)],
                         capture_output=True,text=True,errors="replace")
        info["drc"]="PASS" if r.returncode==0 else "FAIL_OR_ERROR"
        info["drc_exit_code"]=r.returncode
        (out/"DRC_console.txt").write_text(r.stdout+"\n"+r.stderr,encoding="utf-8")
    report.write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({k:v for k,v in info.items() if k!="items"},indent=2))
    print("Candidate only:",panelpath)
    return 0 if info["drc"]=="PASS" else 2

if __name__=="__main__":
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
            step("Controle stackup")
            if b.GetCopperLayerCount()!=2 or abs(b.GetDesignSettings().GetBoardThickness()-mm(1.6))>mm(0.001):
                raise RuntimeError("Stackup incompatible: "+str(path))
            step("Contour")
            bb=findBoardBoundingBox(b)
            step("Inventaire")
            result={"w":bb.GetWidth(),"h":bb.GetHeight(),"count":count(b)}
            Path(sys.argv[3]).write_text(json.dumps(result),encoding="utf-8")
            step("Sonde terminee")
        # Child has finished all writes; avoid repeated native teardown of
        # wx/pcbnew global state. Never suppress errors during board loading.
        sys.stdout.flush(); sys.stderr.flush(); os._exit(0)
    sys.exit(main())
