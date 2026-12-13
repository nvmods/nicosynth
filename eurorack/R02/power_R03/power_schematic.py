"""Readable, wired KiCad schematics. All pin identities come from power_design.
Grid unit = 1.27 mm. A graph audit checks every electrical pin and labelled
wire component before serialization. No change to circuit or PCB nets.
"""
import json
import uuid
from collections import defaultdict, Counter

def q(s): return json.dumps(str(s),ensure_ascii=False)
def uid(): return str(uuid.uuid4())
def mm(n): return f"{n*1.27:.4f}".rstrip("0").rstrip(".") or "0"
def xy(p): return " ".join(mm(n) for n in p)
def offset(p,x,y): return p[0]+x,p[1]+y

FONT='(effects (font (size 1.27 1.27)))'
SMALL='(effects (font (size 1.0 1.0)))'
HIDE='(effects (font (size 1.27 1.27)) hide)'
STROKE='(stroke (width 0.254) (type default))'

def line(*pts):
    return "(polyline (pts "+" ".join(f"(xy {xy(p)})" for p in pts)+f") {STROKE} (fill (type none)))"
def rect(a,b):
    return f"(rectangle (start {xy(a)}) (end {xy(b)}) {STROKE} (fill (type none)))"
def pin(n,p,angle,length,name):
    x,y=p
    return f'(pin passive line (at {xy((x,-y))} {angle}) (length {mm(length)}) (name {q(name)} {SMALL}) (number {q(n)} {SMALL}))'

class Sheet:
    def __init__(self,d,paper):
        self.d=d; self.paper=paper; self.root=uid()
        self.parts={c["ref"]:c for c in d["parts"]}
        self.libs=[];self.objects=[];self.placed={};self.pins={}
        self.segments=defaultdict(set);self.labels=defaultdict(dict);self.nc=set()
    def title(self,text,p,size=2):
        self.objects.append(f'(text {q(text)} (at {xy(p)} 0) (effects (font (size {size} {size}) (bold)) (justify left)) (uuid {uid()}))')
    def wire(self,net,*pts):
        for a,b in zip(pts,pts[1:]):
            if a==b:continue
            if a[0]!=b[0] and a[1]!=b[1]: raise ValueError(f"Nonorthogonal {net} {a} {b}")
            self.segments[net].add(tuple(sorted((a,b))))
    def label(self,net,p,angle=0):
        self.labels[net][p]=angle
    def add(self,ref,p,kind="h",reverse=False):
        if ref in self.placed:raise ValueError("Duplicate "+ref)
        c=self.parts[ref]; self.placed[ref]=p
        sym="Part_"+ref; libid="NicoPower:"+sym
        # Pin positions in screen grid. Geometry in library uses Y up.
        g=[]; spec={}
        def make(n,dx,dy,a,l):
            spec[str(n)]=((dx,dy),a,l)
        if kind in ("switch","linear"):
            g=[rect((-8,8),(8,-8))] if kind=="switch" else [rect((-8,4),(8,-4))]
            if kind=="switch":
                make(1,-12,-2,0,4);make(2,12,-2,180,4)
                make(3,-2,12,90,4);make(4,12,4,180,4);make(5,4,12,90,4)
            else:
                # 7912 has GND=1 IN=2, positive regulator IN=1 GND=2.
                make(2 if reverse else 1,-12,0,0,4)
                make(3,12,0,180,4)
                make(1 if reverse else 2,0,10,90,6)
            name_y=10 if kind=="switch" else 6
            value_y=-10 if kind=="switch" else -6
            # References and value are above body, clear of output/feedback pins.
            refpos=offset(p,0,-12 if kind=="switch" else -8)
            valpos=offset(p,0,-10 if kind=="switch" else -6)
        elif kind in ("conn","conn_right","idc"):
            if kind=="idc":
                g=[rect((-4,8),(4,-8))]
                for n in range(1,17):
                    make(n,-8 if n%2 else 8,-7+2*((n-1)//2),0 if n%2 else 180,4)
                refpos=offset(p,0,-12);valpos=offset(p,0,-10)
            else:
                nums=sorted(c["nets"],key=int)
                h=(len(nums)-1)
                g=[rect((-3,h+2),(3,-h-2))]
                for i,n in enumerate(nums):
                    pos=nums[-1-i] if reverse else n
                    make(pos,8 if kind=="conn_right" else -8,2*i-h,180 if kind=="conn_right" else 0,5)
                refpos=offset(p,0,-h-5);valpos=offset(p,0,-h-3)
        else:
            # Standard IEC resistor/fuse, capacitor plates, diode and coil.
            vert=kind=="v"
            def geom(x,y): return (-y,x) if vert else (x,y)
            def gl(*pts): return line(*(geom(*z) for z in pts))
            def gr(a,b):
                aa,bb=geom(*a),geom(*b)
                return rect((min(aa[0],bb[0]),max(aa[1],bb[1])),(max(aa[0],bb[0]),min(aa[1],bb[1])))
            # Horizontal default pin 1 left, vertical default pin 1 top.
            n1,n2=(2,1) if reverse else (1,2)
            if vert:
                make(n1,0,-4,270,2);make(n2,0,4,90,2)
            else:
                make(n1,-4,0,0,2);make(n2,4,0,180,2)
            if ref.startswith("C"):
                # Pin 1 positive for electrolytic. Draw plates and explicit plus.
                g=[gl((-2,0),(-.8,0)),gl((.8,0),(2,0)),gl((-.8,-2),(-.8,2)),gl((.8,-2),(.8,2))]
                if "uF" in c["value"]:
                    s=1 if reverse else -1
                    g += [gl((s*2.7,.8),(s*2.7,2.4)),gl((s*1.9,1.6),(s*3.5,1.6))]
            elif ref.startswith("D"):
                # Cathode bar at pin 1; diode triangle-like wedge points to it.
                s=-1 if not reverse else 1
                g=[gl((-2,0),(-1.5,0)),gl((1.5,0),(2,0)),
                   gl((s*1.5,-1.7),(s*1.5,1.7)),
                   gl((-s*1.5,-1.7),(-s*1.5,1.7),(s*1.5,0),(-s*1.5,-1.7))]
                if "LED" in c["value"]:
                    g += [gl((-.8,2),(.2,3.2),(-.5,3.1)),gl((.7,2),(1.7,3.2),(1,3.1))]
                elif "SB560" in c["value"]:
                    g += [gl((s*1.5,1.7),(s*2.1,1.7),(s*2.1,1.1)),
                          gl((s*1.5,-1.7),(s*.9,-1.7),(s*.9,-1.1))]
            elif ref.startswith("L"):
                g=[gl((-2,0),(-1.7,1),(-1.4,1),(-1.1,0),(-.8,1),(-.5,1),(-.2,0),
                      (.1,1),(.4,1),(.7,0),(1,1),(1.3,1),(1.6,0),(2,0))]
            else:
                g=[gr((-2,1),(2,-1))]
                if ref.startswith("F"):g.append(gl((-2,0),(2,0)))
            if vert:
                refpos=offset(p,3,-1);valpos=offset(p,3,1)
            else:
                refpos=offset(p,0,-3);valpos=offset(p,0,-1.5)
        if set(spec)!=set(c["nets"]):raise ValueError("Pin inventory "+ref)
        pin_hide="" if kind in ("switch","linear","conn","conn_right","idc") else "(pin_numbers hide) "
        name_hide="" if kind in ("switch","linear") else "hide"
        fields=(f'(property "Reference" {q(ref.rstrip("0123456789"))} (at 0 0 0) {FONT}) '
                f'(property "Value" {q(c["value"])} (at 0 0 0) {FONT}) '
                f'(property "Footprint" {q(c["fp"])} (at 0 0 0) {HIDE})')
        definition=f'(symbol {q(libid)} {pin_hide}(pin_names (offset 0.508) {name_hide}) (exclude_from_sim no) (in_bom yes) (on_board yes) {fields} '
        definition+=f'(symbol "{sym}_0_1" '+ " ".join(g)+")"
        definition+=f'(symbol "{sym}_1_1" '
        for n,(pos,a,l) in spec.items():
            definition+=pin(n,pos,a,l,c["names"].get(n,n))
            absolute=offset(p,*pos);net=c["nets"][n]
            self.pins[(ref,n)]=(absolute,net)
            if net is None:self.nc.add(absolute)
        definition+="))";self.libs.append(definition)
        # Keep the schematic values compact without changing electrical data/BOM.
        val=c["value"]
        val=val.replace(" reverse protection","").replace(" reverse discharge","").replace(" Isat >= 4A","").replace(" Isat >= 2A","").replace(" low ESR","").replace(" preload","").replace(" damping","")
        fieldfx='(effects (font (size 1.0 1.0)) (justify left))' if kind=="v" else SMALL
        fields=(f'(property "Reference" {q(ref)} (at {xy(refpos)} 0) {fieldfx}) '
                f'(property "Value" {q(val)} (at {xy(valpos)} 0) {fieldfx}) '
                f'(property "Footprint" {q(c["fp"])} (at {xy(p)} 0) {HIDE})')
        self.objects.append(f'(symbol (lib_id {q(libid)}) (at {xy(p)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {uid()}) {fields} '+
            " ".join(f'(pin {q(n)} (uuid {uid()}))' for n in spec)+
            f' (instances (project {q(self.d["name"])} (path "/{self.root}" (reference {q(ref)}) (unit 1)))))')
        return {n:self.pins[(ref,n)][0] for n in spec}
    def finish(self,folder):
        if set(self.placed)!=set(self.parts):raise ValueError("Missing parts "+str(set(self.parts)-set(self.placed)))
        # Split all wires at intended endpoints / labels / pins. Every isolated
        # component of a named net must contain its own matching KiCad label.
        pins_by_net=defaultdict(set)
        for p,net in self.pins.values():
            if net:pins_by_net[net].add(p)
        if set(pins_by_net)!=set(self.segments):raise ValueError("Missing net wires")
        all_segments={}
        def on(p,a,b):
            return (a[0]==b[0]==p[0] and a[1]<=p[1]<=b[1]) or (a[1]==b[1]==p[1] and a[0]<=p[0]<=b[0])
        for net,segments in self.segments.items():
            nodes={p for seg in segments for p in seg}|pins_by_net[net]|set(self.labels[net])
            split=set()
            for a,b in segments:
                ps=sorted(p for p in nodes if on(p,a,b))
                split.update(zip(ps,ps[1:]))
            adj=defaultdict(set)
            for a,b in split:adj[a].add(b);adj[b].add(a)
            if not (pins_by_net[net]|set(self.labels[net]))<=set(adj):raise ValueError("Unwired pins/labels "+net)
            remaining=set(adj);groups=[]
            while remaining:
                todo=[remaining.pop()];group=set(todo)
                while todo:
                    p=todo.pop()
                    for z in adj[p]-group:group.add(z);remaining.discard(z);todo.append(z)
                groups.append(group)
            if len(groups)>1 and any(not group&set(self.labels[net]) for group in groups):
                raise ValueError("Unlabelled disconnected group "+net)
            all_segments[net]=split
            for p,nbr in adj.items():
                if len(nbr)>=3:self.objects.append(f'(junction (at {xy(p)}) (diameter 0) (color 0 0 0 0) (uuid {uid()}))')
            for a,b in sorted(split):
                self.objects.append(f'(wire (pts (xy {xy(a)}) (xy {xy(b)})) (stroke (width 0) (type default)) (uuid {uid()}))')
            for p,angle in self.labels[net].items():
                just="left" if angle==0 else "right"
                self.objects.append(f'(label {q(net)} (at {xy(p)} {angle}) (effects (font (size 1.0 1.0)) (justify {just} bottom)) (uuid {uid()}))')
        # A foreign endpoint on another wire would silently short nets.
        for net,segs in all_segments.items():
            ends={p for seg in segs for p in seg}
            for other,osegs in all_segments.items():
                if net==other:continue
                for p in ends:
                    if any(on(p,*seg) for seg in osegs):
                        raise ValueError(f"Accidental contact {net}/{other} at {p}")
        for p in self.nc:
            if any(on(p,*seg) for segs in all_segments.values() for seg in segs):
                raise ValueError("NC touching wire")
            self.objects.append(f'(no_connect (at {xy(p)}) (uuid {uid()}))')
        name=self.d["name"]
        data=f'(kicad_sch (version 20231120) (generator eeschema) (uuid {self.root}) (paper "{self.paper}") (title_block (title "{name} - NON QUALIFIE"))\n(lib_symbols\n'+"\n".join(self.libs)+")\n"+"\n".join(self.objects)+'\n(sheet_instances (path "/" (page "1"))))\n'
        path=folder/(name+".kicad_sch");path.write_text(data,encoding="utf-8")
        lib='(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n'+"\n".join(x.replace('"NicoPower:Part_','"Part_',1) for x in self.libs)+")\n"
        (folder/"NicoPower.kicad_sym").write_text(lib,encoding="utf-8")
        (folder/"sym-lib-table").write_text('(sym_lib_table (version 7) (lib (name "NicoPower")(type "KiCad")(uri "${KIPRJMOD}/NicoPower.kicad_sym")(options "")(descr "NicoSynth power candidates")))\n'.replace("\\$","$"),encoding="utf-8")
        return path

class Block:
    def __init__(self,s,x,y): self.s=s;self.o=(x,y)
    def p(self,p):return offset(self.o,*p)
    def add(self,ref,x,y,kind="h",reverse=False):return self.s.add(ref,self.p((x,y)),kind,reverse)
    def w(self,net,*points):self.s.wire(net,*(self.p(p) for p in points))
    def l(self,net,x,y,angle=0):self.s.label(net,self.p((x,y)),angle)
    def title(self,t):self.s.title(t,self.p((0,-15)))
    def stub(self,net,x,y,x2,y2,angle=0):
        self.w(net,(x,y),(x2,y2));self.l(net,x2,y2,angle)

def input_stage(s):
    b=Block(s,15,28);b.title("1  Entree DC et protection")
    b.add("J1",10,10,"conn_right");b.add("F1",34,9);b.add("D1",56,9,reverse=True);b.add("C1",78,19,"v")
    b.w("DC_IN",(18,9),(30,9));b.w("FUSED_IN",(38,9),(52,9))
    b.w("VIN",(60,9),(78,9),(92,9));b.w("VIN",(78,9),(78,15));b.l("VIN",92,9)
    b.w("GND",(18,11),(22,11),(22,29),(78,29));b.w("GND",(78,23),(78,29));b.l("GND",22,29)

def buck(s,x,y,mode):
    b=Block(s,x,y)
    neg=mode=="N";digital=mode=="5"
    refs={"P":("U1","C2","C3","D2","L1","C4","R2","R1"),
          "N":("U2","C8","C9","D5","L2","C10","R5","R4"),
          "5":("U3","C14","C15","D8","L3","C16",None,None)}[mode]
    u,ca,cb,d,l,co,rhi,rlo=refs
    sw="SW_"+mode;ret="PRE_N" if neg else "GND";out="GND" if neg else "PRE_"+mode
    b.title({"P":"2  Abaisseur +15,5 V","N":"4  Inverseur -15,5 V","5":"6  Abaisseur +5 V"}[mode])
    b.add(u,55,12,"switch")
    b.add(ca,15,20,"v");b.add(cb,29,20,"v")
    b.add(d,77,20,"v");b.add(l,93,10);b.add(co,110,20,"v")
    b.w("VIN",(5,10),(43,10));b.l("VIN",5,10)
    for xx in (15,29):b.w("VIN",(xx,10),(xx,16))
    b.w(sw,(67,10),(89,10));b.w(sw,(77,10),(77,16))
    b.w(out,(97,10),(166,10));b.w(out,(110,10),(110,16));b.l(out,166,10)
    b.w(ret,(29 if neg else 15,42),(160,42));b.l(ret,160,42)
    if neg:b.stub("GND",15,24,15,29)
    else:b.w(ret,(15,24),(15,42))
    for xx in (29,77,110):b.w(ret,(xx,24),(xx,42))
    for xx in (53,59):b.w(ret,(xx,24),(xx,42))
    if digital:
        b.w(out,(67,16),(70,16),(70,30),(125,30),(125,10))
    else:
        fb="FB_"+mode
        b.add(rhi,140,20,"v");b.add(rlo,140,34,"v")
        b.w(out,(140,10),(140,16))
        b.w(fb,(140,24),(140,30))
        b.w(fb,(67,16),(70,16),(70,27),(140,27))
        b.w(ret,(140,38),(140,42))
        if neg:
            b.add("R6",158,20,"v");b.w(out,(158,10),(158,16));b.w(ret,(158,24),(158,42))

def post(s,x,y,neg):
    b=Block(s,x,y);b.title("5  Regulation lineaire -12 V" if neg else "3  Regulation lineaire +12 V")
    pre="PRE_N" if neg else "PRE_P";raw="RAW_N" if neg else "RAW_P";out="-12V" if neg else "+12V"
    u,ci,ca,cb,d,f,r,led,j=("U5","C11","C12","C13","D6","F3","R7","D7","J3") if neg else ("U4","C5","C6","C7","D3","F2","R3","D4","J2")
    b.add(u,48,10,"linear",neg)
    b.add(ci,17,25,"v",neg);b.add(ca,78,25,"v",neg);b.add(cb,99,25,"v",neg)
    b.add(d,48,-1,"h",neg);b.add(f,125,10);b.add(j,179,11,"conn",neg)
    b.w(pre,(5,10),(36,10));b.l(pre,5,10)
    b.w(pre,(17,10),(17,21));b.w(pre,(27,10),(27,-1),(44,-1))
    b.w(raw,(60,10),(121,10));b.w(raw,(52,-1),(70,-1),(70,10))
    for xx in (78,99):b.w(raw,(xx,10),(xx,21))
    b.w(out,(129,10),(171,10));b.l(out,137,10)
    b.w("GND",(17,46),(163,46));b.l("GND",17,46)
    for xx in (17,78,99):b.w("GND",(xx,29),(xx,46))
    b.w("GND",(48,20),(48,46))
    b.w("GND",(171,12),(165,12),(165,46),(163,46))
    lednet="LED_N" if neg else "LED_P"
    if neg:
        b.add(led,150,24,"v");b.add(r,150,36,"v",True)
    else:
        b.add(r,150,24,"v");b.add(led,150,36,"v",True)
    b.w(out,(150,10),(150,20))
    b.w(lednet,(150,28),(150,32));b.w("GND",(150,40),(150,46))

def filter5(s,x,y):
    b=Block(s,x,y);b.title("7  Filtre LC amorti et sortie +5 V")
    b.add("L4",28,10);b.add("C17",57,25,"v")
    b.add("R8",79,22,"v");b.add("C18",79,35,"v")
    b.add("F4",125,10);b.add("R9",150,24,"v");b.add("D9",150,36,"v",True)
    b.add("J4",179,11,"conn")
    b.w("PRE_5",(5,10),(24,10));b.l("PRE_5",5,10)
    b.w("RAW_5",(32,10),(121,10));b.w("RAW_5",(57,10),(57,21));b.w("RAW_5",(79,10),(79,18))
    b.w("DAMP_5",(79,26),(79,31))
    b.w("+5V",(129,10),(171,10));b.l("+5V",137,10);b.w("+5V",(150,10),(150,20))
    b.w("LED_5",(150,28),(150,32))
    b.w("GND",(57,46),(165,46));b.l("GND",57,46)
    b.w("GND",(57,29),(57,46));b.w("GND",(79,39),(79,46));b.w("GND",(150,40),(150,46))
    b.w("GND",(171,12),(165,12),(165,46))

def draw_psu(s):
    input_stage(s)
    s.title("NS-PSU90 HYBRID V2   |   19-20 V DC   |   CANDIDAT NON QUALIFIE",(145,18),3)
    s.title("Rails separes - valeurs provisoires - GND commun, PRE_N negatif",(145,26),1.6)
    for y,m in ((90,"P"),(169,"N"),(248,"5")):
        buck(s,15,y,m)
        if m=="5":filter5(s,226,y)
        else:post(s,226,y,m=="N")
    s.title("Dissipateurs isoles si necessaire. Ne pas relier PRE_N au GND.",(15,309),1.6)

def draw_bus(s):
    s.title("NS-BUS12   |   Distribution Eurorack 16 broches",(15,12),2.5)
    s.title("Broches 1-2 = -12 V (rouge) ; 13-16 CV/GATE non raccordees",(15,19),1.5)
    p=s.add("J1",(53,34),"conn")
    for n,pt in p.items():
        net=s.parts["J1"]["nets"][n];z=offset(pt,-9,0);s.wire(net,z,pt);s.label(net,z,180)
    for i in range(12):
        ref=f"J{i+2}";x=48+(i%4)*77;y=73+(i//4)*47
        p=s.add(ref,(x,y),"idc")
        for n,pt in p.items():
            net=s.parts[ref]["nets"][n]
            if net:
                z=offset(pt,-8 if int(n)%2 else 8,0)
                s.wire(net,pt,z);s.label(net,z,180 if int(n)%2 else 0)

def write_schematic(folder,d):
    s=Sheet(d,"A2" if d["name"]=="NS_PSU90" else "A3")
    if d["name"]=="NS_PSU90":draw_psu(s)
    elif d["name"]=="NS_BUS12":draw_bus(s)
    else:raise ValueError("Unknown board "+d["name"])
    return s.finish(folder)
