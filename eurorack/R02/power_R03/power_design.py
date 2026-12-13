#!/usr/bin/env python3
"""NicoSynth power candidate: 19 V external brick, two isolated 12 V converters,
one 5 V buck, twelve-slot power-only bus. Source-of-truth for PCB and schematic.
No mains circuit. No fabrication release. Run under KiCad 10 Python.
"""
from pathlib import Path
import argparse
import csv
import json
import math
import shutil
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

HERE=Path(__file__).resolve().parent
PANEL_QTY=5
RAILS={"+12V":2.0,"-12V":1.5,"+5V":1.0}
THL="NicoPower:THL30_1in"
TSR="NicoPower:TSR2_SIP3"
TERM2="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
TERM4="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal"
IDC="Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical"
CP="Capacitor_THT:CP_Radial_D6.3mm_P2.50mm"
CER="Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm"
HOLE="MountingHole:MountingHole_3.2mm_M3"
BUS_PINS=("-12V","-12V","GND","GND","GND","GND","GND","GND",
          "+12V","+12V","+5V","+5V",None,None,None,None)
# Top view: manufacturer's bottom view reflected in Y, input row facing up.
# Body center origin. Confirm printed template against a real THL before ordering.
THL_PADS={"1":(-2.54,-10.16),"2":(2.54,-10.16),"6":(10.16,-10.16),
          "3":(-10.16,10.16),"4":(0,10.16),"5":(10.16,10.16)}
TSR_PADS={"1":(0,0),"2":(2.54,0),"3":(5.08,0)}

def part(ref,value,fp,at,nets,angle=0,names=None):
    if not isinstance(nets,dict): nets={str(i+1):n for i,n in enumerate(nets)}
    return {"ref":ref,"value":value,"fp":fp,"at":at,"angle":angle,
            "nets":nets,"names":names or {}}

def psu():
    # GND is common with input return via the one continuous PCB return trunk.
    # U2 is isolated: +Vout -> GND, -Vout -> -12V.
    names={"1":"VIN+","2":"VIN-","3":"VOUT+","4":"TRIM","5":"VOUT-","6":"REMOTE"}
    parts=[
      part("J1","PROTECTED_DC_IN",TERM2,(8,12),["VIN","GND"]),
      part("U1","THL 30-2412WI",THL,(35,38),
           {"1":"VIN","2":"GND","3":"+12V","4":None,"5":"GND","6":None},names=names),
      part("U2","THL 30-2412WI",THL,(82,38),
           {"1":"VIN","2":"GND","3":"GND","4":None,"5":"-12V","6":None},names=names),
      part("U3","TSR 2-2450",TSR,(115,30),["VIN","GND","+5V"],
           names={"1":"VIN","2":"GND","3":"VOUT"}),
      part("C1","22uF 50V",CP,(130,12),["VIN","GND"]),
      part("C2","47uF 25V",CP,(24.84,59),["+12V","GND"]),
      part("C3","100nF 50V",CER,(24.84,69),["+12V","GND"]),
      part("C4","47uF 25V",CP,(89.66,59),["GND","-12V"]),
      part("C5","100nF 50V",CER,(89.66,69),["GND","-12V"]),
      part("C6","47uF 16V",CP,(120.08,59),["+5V","GND"]),
      part("C7","100nF 50V",CER,(120.08,69),["+5V","GND"]),
      part("J2","+12V OUT",TERM2,(24.84,80),["+12V","GND"]),
      part("J3","-12V OUT",TERM2,(87.08,80),["GND","-12V"]),
      part("J4","+5V OUT",TERM2,(120.08,80),["+5V","GND"]),
    ]
    return {"name":"NS_PSU90","size":(150,90),"parts":parts,
            "holes":[(4,4),(146,4),(4,86),(146,86)]}

def bus():
    parts=[part("J1","POWER IN",TERM4,(8,8),["-12V","GND","+12V","+5V"],-90)]
    for i in range(12):
        names={str(n):("CV NC" if n in (13,14) else "GATE NC" if n in (15,16)
                       else BUS_PINS[n-1]) for n in range(1,17)}
        parts.append(part(f"J{i+2}","EURORACK 16",IDC,(30+i*18,10),BUS_PINS,names=names))
    return {"name":"NS_BUS12","size":(250,40),"parts":parts,
            "holes":[(20,4),(245,4),(5,35),(245,35)]}

def q(s): return json.dumps(str(s),ensure_ascii=False)
def uid(): return str(uuid.uuid4())

def write_custom_footprints(folder):
    lib=folder/"NicoPower.pretty"; lib.mkdir()
    def create(name,pads,rect,drill,size):
        x1,y1,x2,y2=rect
        def outline(layer,margin,width):
            return f'(fp_rect (start {x1-margin} {y1-margin}) (end {x2+margin} {y2+margin}) (stroke (width {width}) (type solid)) (fill none) (layer "{layer}"))'
        body=[f'(footprint "{name}" (version 20240108) (generator pcbnew) (layer "F.Cu") (attr through_hole)',
          f'(fp_text reference "REF**" (at 0 {y1-1.6}) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
          f'(fp_text value "{name}" (at 0 {y2+1.6}) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
          outline("F.Fab",0,.1),outline("F.SilkS",.15,.12),outline("F.CrtYd",.5,.05)]
        for n,(x,y) in pads.items():
            shape="rect" if n=="1" else "circle"
            body.append(f'(pad "{n}" thru_hole {shape} (at {x} {y}) (size {size} {size}) (drill {drill}) (layers "*.Cu" "*.Mask"))')
        body.append(")")
        (lib/(name+".kicad_mod")).write_text("\n".join(body)+"\n",encoding="utf-8")
    create("THL30_1in",THL_PADS,(-12.7,-12.7,12.7,12.7),1.4,2.4)
    create("TSR2_SIP3",TSR_PADS,(-4.5,-3.89,9.5,3.61),.9,1.8)
    (folder/"fp-lib-table").write_text('(fp_lib_table (version 7) (lib (name "NicoPower")(type "KiCad")(uri "${KIPRJMOD}/NicoPower.pretty")(options "")(descr "NicoSynth power candidates")))\n',encoding="utf-8")

def write_tables(folder,d):
    with (folder/"BOM.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter=";");w.writerow(["Reference","Value","Footprint","Qty_per_board","Qty_for_5"])
        for c in d["parts"]: w.writerow([c["ref"],c["value"],c["fp"],1,5])
    with (folder/"NETS.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter=";");w.writerow(["Reference","Pin","Net"])
        for c in d["parts"]:
            for n,net in c["nets"].items(): w.writerow([c["ref"],n,net or "NC"])

def write_schematic(folder,d):
    """Native embedded symbols; pin labels are the same source as PCB pad nets."""
    root=uid(); name=d["name"]; libs=[]; placed=[]
    effects='(effects (font (size 1.27 1.27)))'
    for k,c in enumerate(d["parts"]):
        sym="Part_"+c["ref"]; libid="NicoPower:"+sym
        pins=sorted(c["nets"],key=int); top=(len(pins)-1)*1.27
        fields=(f'(property "Reference" {q(c["ref"].rstrip("0123456789"))} (at 0 {top+5.08} 0) {effects}) '
                f'(property "Value" {q(c["value"])} (at 0 {-top-5.08} 0) {effects}) '
                f'(property "Footprint" {q(c["fp"])} (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        body=[f'(symbol {q(libid)} (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes) {fields}',
          f'(symbol "{sym}_0_1" (rectangle (start -5.08 {top+2.54}) (end 10.16 {-top-2.54}) (stroke (width 0.254) (type default)) (fill (type background))))',
          f'(symbol "{sym}_1_1"']
        for j,n in enumerate(pins):
            y=round(top-j*2.54,4)
            pn=c["names"].get(n,n)
            body.append(f'(pin passive line (at -10.16 {y} 0) (length 5.08) (name {q(pn)} {effects}) (number {q(n)} {effects}))')
        body+=[')',')'];libs.append("\n".join(body))
        # A3: four columns x four rows with space for 16-pin symbols.
        x=45.72+(k%4)*96.52; y=38.1+(k//4)*66.04
        sid=uid()
        fields=(f'(property "Reference" {q(c["ref"])} (at {x} {y-top-5.08} 0) {effects}) '
                f'(property "Value" {q(c["value"])} (at {x} {y+top+5.08} 0) {effects}) '
                f'(property "Footprint" {q(c["fp"])} (at {x} {y} 0) (effects (font (size 1.27 1.27)) hide))')
        placed.append(f'(symbol (lib_id {q(libid)}) (at {x} {y} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {sid}) {fields} '+
                      " ".join(f'(pin {q(n)} (uuid {uid()}))' for n in pins)+
                      f' (instances (project {q(name)} (path "/{root}" (reference {q(c["ref"])}) (unit 1)))))')
        for j,n in enumerate(pins):
            yy=round(y-top+j*2.54,4); xx=round(x-10.16,4)
            net=c["nets"][n]
            if net is None:
                placed.append(f'(no_connect (at {xx} {yy}) (uuid {uid()}))')
            else:
                lx=round(xx-5.08,4)
                placed.append(f'(wire (pts (xy {lx} {yy}) (xy {xx} {yy})) (stroke (width 0) (type default)) (uuid {uid()}))')
                placed.append(f'(label {q(net)} (at {lx} {yy} 180) (effects (font (size 1.27 1.27)) (justify right bottom)) (uuid {uid()}))')
    sch=f'(kicad_sch (version 20231120) (generator eeschema) (uuid {root}) (paper "A3") (title_block (title "{name} - NON QUALIFIE"))\n(lib_symbols\n'+"\n".join(libs)+")\n"+"\n".join(placed)+'\n(sheet_instances (path "/" (page "1"))))\n'
    path=folder/(name+".kicad_sch");path.write_text(sch,encoding="utf-8")
    # Keep a project-local symbol library for editing; embedded definitions have qualified names.
    libtext='(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n'+"\n".join(x.replace('"NicoPower:Part_','"Part_',1) for x in libs)+")\n"
    (folder/"NicoPower.kicad_sym").write_text(libtext,encoding="utf-8")
    (folder/"sym-lib-table").write_text('(sym_lib_table (version 7) (lib (name "NicoPower")(type "KiCad")(uri "${KIPRJMOD}/NicoPower.kicad_sym")(options "")(descr "NicoSynth power candidates")))\n',encoding="utf-8")
    return path

class Layout:
    def __init__(self,d,folder):
        import pcbnew as p
        from generer_panel import footprint_root
        self.p=p;self.b=p.BOARD();self.b.SetCopperLayerCount(2)
        self.b.GetDesignSettings().SetBoardThickness(1600000)
        self.root=footprint_root();self.folder=folder;self.d=d
        self.nets={};self.pads={}
        for name in sorted({n for c in d["parts"] for n in c["nets"].values() if n}):
            net=p.NETINFO_ITEM(self.b,name);self.b.Add(net);self.nets[name]=net
        for c in d["parts"]: self.add(c)
        for i,xy in enumerate(d["holes"],1):
            self.add(part(f"H{i}","M3",HOLE,xy,{}),hole=True)
        w,h=d["size"]
        for a,z in zip([(0,0),(w,0),(w,h),(0,h)],[(w,0),(w,h),(0,h),(0,0)]):
            e=p.PCB_SHAPE(self.b);e.SetShape(p.SHAPE_T_SEGMENT);e.SetLayer(p.Edge_Cuts)
            e.SetStart(self.pt(a));e.SetEnd(self.pt(z));e.SetWidth(50000);self.b.Add(e)
    def pt(self,xy): return self.p.VECTOR2I(*(int(round(v*1000000)) for v in xy))
    def add(self,c,hole=False):
        p=self.p;lib,name=c["fp"].split(":",1)
        directory=(self.folder if lib=="NicoPower" else self.root)/(lib+".pretty")
        f=p.FootprintLoad(str(directory),name)
        if f is None: raise RuntimeError("Missing footprint: "+c["fp"])
        f.SetFPID(p.LIB_ID(lib,name))
        f.SetReference(c["ref"]);f.SetValue(c["value"])
        f.SetOrientationDegrees(c["angle"]);f.SetPosition(self.pt(c["at"]))
        self.b.Add(f)
        pads={x.GetNumber():x for x in f.Pads() if x.GetNumber()}
        if not hole and set(pads)!=set(c["nets"]): raise RuntimeError("Unexpected pad numbering "+c["ref"])
        for n,net in c["nets"].items():
            pad=pads[n]
            if net: pad.SetNet(self.nets[net])
            pos=pad.GetPosition()
            self.pads[(c["ref"],n)]=(pos.x/1000000,pos.y/1000000,net)
    def xy(self,ref,n,expected=None):
        x,y,net=self.pads[(ref,str(n))]
        if expected and math.dist((x,y),expected)>.002:
            raise RuntimeError(f"Unexpected pad position {ref}.{n}: {(x,y)} vs {expected}")
        return x,y
    def track(self,net,side,width,*points):
        p=self.p
        for a,z in zip(points,points[1:]):
            if math.dist(a,z)<.000001:continue
            t=p.PCB_TRACK(self.b);t.SetStart(self.pt(a));t.SetEnd(self.pt(z))
            t.SetWidth(round(width*1000000));t.SetLayer(p.F_Cu if side=="F" else p.B_Cu)
            t.SetNet(self.nets[net]);self.b.Add(t)
    def text(self,msg,xy,size=1):
        p=self.p;t=p.PCB_TEXT(self.b);t.SetText(msg);t.SetPosition(self.pt(xy));t.SetLayer(p.F_SilkS)
        t.SetTextSize(self.pt((size,size)));t.SetTextThickness(round(size*.15*1000000));self.b.Add(t)
    def save(self):
        path=self.folder/(self.d["name"]+".kicad_pcb")
        if not self.p.SaveBoard(str(path),self.b): raise RuntimeError("SaveBoard failed")
        # Reload and compare actual serialized pad/net membership.
        check=self.p.LoadBoard(str(path))
        if check is None: raise RuntimeError("Reload failed")
        actual=defaultdict(set)
        refs=set()
        for fp in check.GetFootprints():
            ref=fp.GetReference()
            if ref.startswith("H"): continue
            refs.add(ref)
            for pad in fp.Pads():
                if pad.GetNetCode()>0:
                    actual[pad.GetNetname()].add((ref,pad.GetNumber()))
        if refs!={c["ref"] for c in self.d["parts"]} or Counter(frozenset(v) for v in actual.values())!=net_groups(self.d):
            raise RuntimeError("Serialized PCB net membership differs")
        return path

def route_psu(l):
    # Input branches leave the input edge; no routing across DC/DC body.
    xy=l.xy;t=l.track
    t("VIN","F",2.4,xy("J1",1,(8,12)),(8,8),(32.46,8),(79.46,8),(115,8),(130,8),xy("C1",1,(130,12)))
    t("GND","B",2.4,xy("J1",2,(13.08,12)),(13.08,17),(37.54,17),(84.54,17),(117.54,17),(132.5,17),xy("C1",2,(132.5,12)))
    for ref,x in (("U1",35),("U2",82)):
        t("VIN","F",1.8,(x-2.54,8),xy(ref,1,(x-2.54,27.84)))
        t("GND","B",1.8,(x+2.54,17),xy(ref,2,(x+2.54,27.84)))
    t("VIN","F",1.2,(115,8),xy("U3",1,(115,30)))
    t("GND","B",1.2,(117.54,17),xy("U3",2,(117.54,30)),(117.54,64))
    t("GND","B",2.4,*[(x,64) for x in (27.34,29.92,45.16,71.84,87.08,89.66,117.54,122.58,125.16)])
    t("GND","B",1.8,xy("U1",5,(45.16,48.16)),(45.16,64))
    t("GND","B",1.8,xy("U2",3,(71.84,48.16)),(71.84,64))
    # Positive output rails and the negative output are on the top copper.
    for net,start,cap1,cap2,output,pin,x in (
        ("+12V",("U1",3),("C2",1),("C3",1),"J2",1,24.84),
        ("-12V",("U2",5),("C4",2),("C5",2),"J3",2,92.16),
        ("+5V",("U3",3),("C6",1),("C7",1),"J4",1,120.08)):
        t(net,"F",1.6,xy(*start),xy(*cap1,(x,59)),xy(*cap2,(x,69)),xy(output,pin,(x,80)))
    for ref,pin,x in (("C2",2,27.34),("C3",2,27.34),("C4",1,89.66),("C5",1,89.66),("C6",2,122.58),("C7",2,122.58),
                      ("J2",2,29.92),("J3",1,87.08),("J4",2,125.16)):
        t("GND","B",1.5,xy(ref,pin),(x,64))
    l.text("NS PSU90 - 19/20V DC ONLY",(75,4),1.2)
    l.text("VIN+   GND",(11,22),.9)
    l.text("+12V  GND",(27.38,88),.9)
    l.text("GND  -12V",(89.62,88),.9)
    l.text("+5V  GND",(122.62,88),.9)
    l.text("EXTERNAL FUSES + REVERSE PROTECTION REQUIRED",(76,54),.85)

def route_bus(l):
    xy=l.xy;t=l.track
    for row in range(6):
        net=BUS_PINS[2*row];y=10+row*2.54
        pts=[]
        for i in range(12):
            ref=f"J{i+2}";x=30+i*18
            pts.extend([xy(ref,2*row+1,(x,y)),xy(ref,2*row+2,(x+2.54,y))])
        for side in ("F","B"):
            t(net,side,1.4,*pts)
        terminal=1 if row==0 else 2 if row<=3 else 3 if row==4 else 4
        pin=xy("J1",terminal,(8,8+(terminal-1)*5.08))
        # Left fanout is ordered by rail, with three independent ground rows.
        for side in ("F","B"):
            t(net,side,1.4,pin,pts[0])
    l.text("NS BUS12   2 oz   CV/GATE NC",(125,2),1.1)
    for i in range(12):
        x=30+i*18;l.text(f"{i+1}  -12 RED",(x+1.27,5),.75)
    for i,msg in enumerate(("-12","GND","+12","+5")):
        l.text(msg,(17,8+i*5.08),.8)
    l.text("POWER ONLY   CHECK RED STRIPE BEFORE CONNECTION",(125,38),1)

def cli_path():
    for path in (Path(sys.executable).parent/"kicad-cli.exe",Path(sys.executable).parent/"kicad-cli"):
        if path.is_file():return str(path)
    return shutil.which("kicad-cli")

def run(cli,args,log):
    with log.open("w",encoding="utf-8") as f:
        f.write(subprocess.list2cmdline([cli,*map(str,args)])+"\n");f.flush()
        return subprocess.run([cli,*map(str,args)],stdout=f,stderr=subprocess.STDOUT,timeout=180).returncode

def net_groups(d):
    groups=defaultdict(set)
    for c in d["parts"]:
        for n,v in c["nets"].items():
            if v:groups[v].add((c["ref"],n))
    return Counter(frozenset(v) for v in groups.values())

def validate_xml(path,d):
    tree=ET.parse(path)
    refs={c.get("ref") for c in tree.findall("./components/comp")}
    if refs!={c["ref"] for c in d["parts"]}:return False
    groups=Counter()
    for net in tree.findall("./nets/net"):
        nodes=frozenset((n.get("ref"),n.get("pin")) for n in net.findall("node"))
        # Explicit no-connect pins may appear as singleton pseudo-nets.
        if len(nodes)>1:groups[nodes]+=1
    return groups==net_groups(d)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,default=HERE/"build_power")
    ap.add_argument("--design-only",action="store_true",help="Generate schematic/BOM/net tables without native PCB tools")
    a=ap.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    cli=cli_path();report={"status":"NON_QUALIFIE","order_quantity":5,
       "required_copper_oz":2,"output_targets_A":RAILS,"boards":[]}
    def write(): (out/"rapport_power.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    for d,router in ((psu(),route_psu),(bus(),route_bus)):
        folder=out/d["name"];folder.mkdir()
        item={"name":d["name"],"size_mm":d["size"],"pcb_generated":False}
        report["boards"].append(item);write()
        print("[POWER] "+d["name"],flush=True)
        write_custom_footprints(folder);write_tables(folder,d);sch=write_schematic(folder,d)
        if not a.design_only:
            # Import existing panel utility from adjacent project directory.
            sys.path.insert(0,str(HERE.parent/"panel_R03"))
            layout=Layout(d,folder);router(layout);pcb=layout.save()
            item["pcb_generated"]=True;item["pcb_pad_parity"]=True;write()
        if cli:
            xml=folder/"NETLIST.xml"
            rc=run(cli,["sch","export","netlist","--format","kicadxml","-o",xml,sch],folder/"netlist.log")
            item["schematic_parity"]=bool(rc==0 and xml.is_file() and validate_xml(xml,d))
            item["erc_exit"]=run(cli,["sch","erc","--exit-code-violations","-o",folder/"ERC.txt",sch],folder/"ERC.log")
            if item["pcb_generated"]:
                item["drc_exit"]=run(cli,["pcb","drc","--exit-code-violations","-o",folder/"DRC.txt",pcb],folder/"DRC.log")
        else:item["native_cli"]="NOT_AVAILABLE"
        write()
    print("Candidate only. Read rapport_power.json. Do not fabricate before release.")
    return 0 if all(x.get("schematic_parity") and x.get("drc_exit")==0 and x.get("erc_exit")==0 for x in report["boards"]) else 2
if __name__=="__main__":sys.exit(main())
