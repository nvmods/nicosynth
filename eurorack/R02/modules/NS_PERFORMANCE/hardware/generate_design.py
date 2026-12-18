#!/usr/bin/env python3
"""Generate candidate KiCad 10 connectivity / placement. Requires pcbnew.
No routes or fabrication release. The project embeds simple pin-number symbols.
"""
import csv, json, math, sys, uuid
from pathlib import Path
import pcbnew as pcb
ROOT=Path(__file__).resolve().parent
LIB=Path('/usr/share/kicad/footprints') if len(sys.argv)<2 else Path(sys.argv[1])
def uid(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'nicosynth-performance-r01/'+key))
def q(v):return json.dumps(str(v),ensure_ascii=False)
# Each tuple: pin number, pin label, net (None = deliberately unconnected).
M=[];F=[]
def add(board,ref,value,fp,pins,xy=None,rot=0,back=False):
    if isinstance(pins,dict):pins=[(str(k),str(k),v) for k,v in pins.items()]
    pins=[(str(n),str(label),v) for n,label,v in pins]
    board.append(dict(ref=ref,value=value,fp=fp,pins=pins,xy=xy,rot=rot,back=back))
rnum=0;cnum=0
def res(net1,net2,value):
    global rnum;rnum+=1;add(M,f'R{rnum}',value,'Resistor_SMD:R_0805_2012Metric',{1:net1,2:net2})
def cap(net1,net2,value,bulk=False):
    global cnum;cnum+=1;add(M,f'C{cnum}',value,'Capacitor_SMD:C_1206_3216Metric' if bulk else 'Capacitor_SMD:C_0805_2012Metric',{1:net1,2:net2})
def hdr(n):return f'Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical'
G='GND';P='+12_PROT';N='-12_PROT';V5='+5V';V3='+3V3'
add(M,'J1','EURORACK 10P', 'Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical',{i:'-12_BUS' if i<=2 else '+12_BUS' if i>=9 else G for i in range(1,11)},(52,100))
add(M,'F1','PTC 0.75A hold','Fuse:Fuse_1812_4532Metric',{1:'+12_BUS',2:'+12_FUSED'})
add(M,'D1','SS34 reverse protection','Diode_SMD:D_SMA',{1:P,2:'+12_FUSED'})
add(M,'D2','SS34 reverse protection','Diode_SMD:D_SMA',{1:'-12_BUS',2:N})
add(M,'U1','R-78B5.0-2.0','Converter_DCDC:Converter_DCDC_RECOM_R-78B-2.0_THT',[(1,'VIN',P),(2,'GND',G),(3,'VOUT',V5)],(10,95))
add(M,'U2','R-78B3.3-2.0','Converter_DCDC:Converter_DCDC_RECOM_R-78B-2.0_THT',[(1,'VIN',P),(2,'GND',G),(3,'VOUT',V3)],(29,95))
for n,v,bulk in [(P,'10u 25V',True),(N,'10u 25V',True),(V5,'22u 10V',True),(V3,'22u 10V',True),(V3,'10u',True),(V3,'100n',False),(V5,'100n',False),(P,'100n',False),(N,'100n',False)]:cap(n,G,v,bulk)
# ESP32 module: use no flash / strap pins except IO0 boot pullup; pinout per WROOM-1.
names=['GND','3V3','EN','IO4','IO5','IO6','IO7','IO15','IO16','IO17','IO18','IO8','USB_D-','USB_D+','IO3','IO46','IO9','IO10','IO11','IO12','IO13','IO14','IO21','IO47','IO48','IO45','IO0','IO35','IO36','IO37','IO38','IO39','IO40','IO41','IO42','RXD0','TXD0','IO2','IO1','GND','GND']
mapping={'GND':G,'3V3':V3,'EN':'EN','IO0':'BOOT','IO4':'SDA','IO5':'SCL','IO6':'MIDI_TX','IO7':'CLOCK_GPIO','IO8':'RESET_GPIO','IO9':'USB_EN','IO10':'USB_OC','IO11':'ENC_A','IO12':'ENC_B','IO13':'ENC_SW','IO14':'MODE_SW','IO15':'HOLD_SW','IO16':'PLAY_SW','IO17':'STOP_SW','USB_D-':'USB_DM_MCU','USB_D+':'USB_DP_MCU','RXD0':'UART_RX','TXD0':'UART_TX'}
add(M,'U3','ESP32-S3-WROOM-1-N8','RF_Module:ESP32-S3-WROOM-1',[(i+1,name,mapping.get(name)) for i,name in enumerate(names)],(10,17))
res(V3,'EN','10k');cap('EN',G,'1u');res(V3,'BOOT','10k')
add(M,'J2','PROGRAM 3V3 TTL (NO POWER)',hdr(6),{1:G,2:'UART_TX',3:'UART_RX',4:'EN',5:'BOOT',6:None})
res('USB_DM_MCU','USB_DM','22R');res('USB_DP_MCU','USB_DP','22R')
add(M,'U4','TPS2051B (ACTIVE HIGH)','Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',[(1,'GND',G),(2,'IN',V5),(3,'IN',V5),(4,'EN','USB_EN'),(5,'nOC','USB_OC'),(6,'OUT','VBUS_HOST'),(7,'OUT','VBUS_HOST'),(8,'OUT','VBUS_HOST')])
res('USB_EN',G,'100k');res('USB_OC',V3,'10k');cap(V5,G,'100n');cap('VBUS_HOST',G,'10u 10V',True)
# Decoupling and DAC. 3V3 I2C pullups, LDAC low, no EEPROM write during playing.
add(M,'U5','MCP4728','Package_SO:MSOP-10_3x3mm_P0.5mm',[(1,'VDD',V3),(2,'SCL','SCL'),(3,'SDA','SDA'),(4,'nLDAC',G),(5,'RDY',None),(6,'A','DAC_A'),(7,'B','DAC_B'),(8,'C','DAC_C'),(9,'D','DAC_D'),(10,'VSS',G)])
res(V3,'SCL','4.7k');res(V3,'SDA','4.7k');cap(V3,G,'100n')
# TL074 pinout (standard quad), gain 1+5.11k/10k = 1.511. Output isolation 1k.
op={4:P,11:N}
for i,(a,b,c) in enumerate([(1,2,3),(7,6,5),(8,9,10),(14,13,12)]):
    op[a]=f'OP{i+1}';op[b]=f'FB{i+1}';op[c]='DAC_'+'ABCD'[i]
    res(f'OP{i+1}',f'FB{i+1}','5.11k 1%');res(f'FB{i+1}',G,'10k 1%');res(f'OP{i+1}',f'CV{i+1}','1k')
add(M,'U6','TL074ID','Package_SO:SOIC-14_3.9x8.7mm_P1.27mm',op)
cap(P,G,'100n');cap(N,G,'100n')
# 5V TTL-compatible buffer. DIN MIDI TX uses a standard loop 220R to +5V and TX.
add(M,'U7','74AHCT125','Package_SO:SOIC-14_3.9x8.7mm_P1.27mm',{1:G,2:'MIDI_TX',3:'MIDI_DRV',4:G,5:'CLOCK_GPIO',6:'CLOCK_DRV',7:G,8:'RESET_DRV',9:'RESET_GPIO',10:G,11:None,12:G,13:V5,14:V5})
res('MIDI_TX',V3,'10k');res('CLOCK_GPIO',G,'100k');res('RESET_GPIO',G,'100k')
res(V5,'MIDI_RING','220R');res('MIDI_DRV','MIDI_TIP','220R');res('CLOCK_DRV','CLOCK','1k');res('RESET_DRV','RESET','1k');cap(V5,G,'100n')
# Front connector: D+/D- in same row surrounded by grounds. Verify stack by physical coordinate.
front_nets=[G,G,'USB_DM','USB_DP',G,G,'VBUS_HOST',G,'MIDI_TIP','MIDI_RING',G,G,'CV1','CV2','CV3','CV4',G,G,'CLOCK','RESET',V3,G,'SDA','SCL','ENC_A','ENC_B','ENC_SW','MODE_SW','HOLD_SW','PLAY_SW','STOP_SW',G]
add(M,'J3','FRONT 32P','Connector_PinHeader_2.54mm:PinHeader_2x16_P2.54mm_Vertical',{i+1:n for i,n in enumerate(front_nets)},(64,35))
# Front back socket: same mating plane; footprint coordinates validated below, map by position.
add(F,'J101','MAIN 32P','Connector_PinSocket_2.54mm:PinSocket_2x16_P2.54mm_Vertical',{i+1:n for i,n in enumerate(front_nets)},(64,35),back=True)
# USB-A + ESD clamp (USBLC6-2SC6 standard pinout) directly beside port.
add(F,'J102','USB HOST','Connector_USB:USB_A_Molex_105057_Vertical',{1:'VBUS_HOST',2:'USB_DM',3:'USB_DP',4:G,'SH':G},(19,18))
add(F,'U101','USBLC6-2SC6','Package_TO_SOT_SMD:SOT-23-6',{1:'USB_DM',2:G,3:'USB_DP',4:'USB_DP',5:'VBUS_HOST',6:'USB_DM'},(12,27),back=True)
# MIDI via 3-wire panel DIN 5 connector (panel hole not yet cut, three short wires).
add(F,'J103','MIDI DIN panel cable 5-4-2',hdr(3),{1:'MIDI_TIP',2:'MIDI_RING',3:G},(44,23),back=True)
# OLED module header; opening is mechanical and must match purchased screen.
add(F,'J104','SSD1306 I2C 3V3 128x64',hdr(4),{1:G,2:V3,3:'SCL',4:'SDA'},(25,41),90)
add(F,'SW101','EC11 encoder + push','Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm_CircularMountingHoles',{'A':'ENC_A','B':'ENC_B','C':G,'S1':'ENC_SW','S2':G,'MP':None},(27,59))
for i,(text,net) in enumerate([('MODE','MODE_SW'),('HOLD','HOLD_SW'),('PLAY','PLAY_SW'),('STOP','STOP_SW')]):
    add(F,f'SW{102+i}',text,'Button_Switch_THT:SW_PUSH_6mm',{1:net,2:G},(12+i*13,75))
for i,net in enumerate(['CV1','CV2','CV3','CV4','CLOCK','RESET']):
    add(F,f'J{105+i}',net,'Connector_Audio:Jack_3.5mm_QingPu_WQP-PJ398SM_Vertical_CircularHoles',{'T':net,'TN':None,'S':G},(15+i%3*20,91+i//3*18))
# Verify mating mapping with actual footprints, not assumed handedness.
TEMP=pcb.BOARD()
def loadfp(c):
    lib,name=c['fp'].split(':');fp=pcb.FootprintLoad(str(LIB/(lib+'.pretty')),name)
    if not fp: raise ValueError(c['fp'])
    fp.SetReference(c['ref']);fp.SetValue(c['value'])
    fp.SetFPID(pcb.LIB_ID(lib,name))
    if c['xy']:fp.SetPosition(pcb.VECTOR2I(pcb.FromMM(c['xy'][0]),pcb.FromMM(c['xy'][1])))
    fp.SetOrientationDegrees(c['rot'])
    if c['back']:fp.SetParent(TEMP);fp.Flip(fp.GetPosition(),False)
    return fp
mfp=loadfp(M[-1]);ffp=loadfp(F[0])
def padmap(fp):return {p.GetNumber():(p.GetPosition().x,p.GetPosition().y) for p in fp.Pads() if p.GetNumber().isdigit()}
mp,fr=padmap(mfp),padmap(ffp)
# PinSocket origin is pin 1, mirrored layout; align pad grid centers.
dx=(min(p[0] for p in mp.values())+max(p[0] for p in mp.values())-min(p[0] for p in fr.values())-max(p[0] for p in fr.values()))//2
dy=(min(p[1] for p in mp.values())+max(p[1] for p in mp.values())-min(p[1] for p in fr.values())-max(p[1] for p in fr.values()))//2
F[0]['xy']=(F[0]['xy'][0]+pcb.ToMM(dx),F[0]['xy'][1]+pcb.ToMM(dy))
ffp=loadfp(F[0]);fr=padmap(ffp)
F[0]['pins']=[]
for pn,pos in fr.items():
    matches=[int(k) for k,v in mp.items() if abs(v[0]-pos[0])<100 and abs(v[1]-pos[1])<100]
    assert len(matches)==1,(pn,pos,matches)
    F[0]['pins'].append((pn,'MATE_'+str(matches[0]),front_nets[matches[0]-1]))
F[0]['pins'].sort(key=lambda p:int(p[0]))
# KiCad schematic: single sheet of compact pin-number blocks and local net labels.
LIB_SYMBOLS=[]
def schematic(name,components):
    rid=uid(name);libs=[];inst=[];other=[]
    for i,c in enumerate(components):
        ref=c['ref'];pins=c['pins'];libid='NSPerformance:'+ref
        split=(len(pins)+1)//2;h=max(5.08,(split-1)*2.54/2+2.54);w=15.24
        x=45.72+(i%7)*104.14;y=50.8+(i//7)*86.36
        pin_defs=[]
        for j,(num,label,net) in enumerate(pins):
            left=j<split;k=j if left else j-split;py=2.54*(split-1)/2-2.54*k
            px=-w-5.08 if left else w+5.08;angle=0 if left else 180
            pin_defs.append(f'(pin passive line (at {px} {py} {angle}) (length 5.08) (name {q(label)} (effects (font (size 1 1)))) (number {q(num)} (effects (font (size 1 1)))))')
            xx=x+px;yy=y-py
            if net:other.append(f'(label {q(net)} (at {xx} {yy} {180 if left else 0}) (effects (font (size 1 1)) (justify left bottom)) (uuid {uid(name+ref+str(num)+"label")}))')
            else:other.append(f'(no_connect (at {xx} {yy}) (uuid {uid(name+ref+str(num)+"nc")}))')
        libs.append(f'''(symbol "{libid}" (pin_names (offset 0.8)) (exclude_from_sim no) (in_bom yes) (on_board yes)
(property "Reference" "{ref.rstrip("0123456789")}" (at 0 {h+2.54} 0) (effects (font (size 1.27 1.27))))
(property "Value" {q(c["value"])} (at 0 {-h-2.54} 0) (effects (font (size 1.27 1.27))))
(property "Footprint" {q(c["fp"])} (at 0 0 0) (effects (font (size 1 1)) (hide yes)))
(symbol "{ref}_0_1" (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))
(symbol "{ref}_1_1" {" ".join(pin_defs)}))''')
        inst.append(f'''(symbol (lib_id "{libid}") (at {x} {y} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {uid(name+ref)})
(property "Reference" "{ref}" (at {x} {y-h-2.54} 0) (effects (font (size 1.27 1.27))))
(property "Value" {q(c["value"])} (at {x} {y+h+2.54} 0) (effects (font (size 1.2 1.2))))
(property "Footprint" {q(c["fp"])} (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))
{" ".join(f'(pin {q(num)} (uuid {uid(name+ref+str(num))}))' for num,_,_ in pins)}
(instances (project "{name}" (path "/{rid}" (reference "{ref}") (unit 1)))))''')
    content=f'(kicad_sch (version 20250114) (generator eeschema) (uuid {rid}) (paper "A0") (title_block (title "NicoSynth Performance R01 - CANDIDAT NON FABRICATION") (rev "R01")) (lib_symbols {" ".join(libs)}) {" ".join(other)} {" ".join(inst)} (embedded_fonts no))'
    (ROOT/(name+'.kicad_sch')).write_text(content)
    LIB_SYMBOLS.extend(x.replace('(symbol "NSPerformance:','(symbol "',1) for x in libs)
    return rid
def pcb_for(name,components,rid,front):
    b=pcb.BOARD()
    nets={}
    for n in sorted({p[2] for c in components for p in c['pins'] if p[2]}):
        net=pcb.NETINFO_ITEM(b,"/"+n);b.Add(net);nets[n]=net
    width,height=(80.8,128.5) if front else (74,112)
    def rect(x1,y1,x2,y2):
        s=pcb.PCB_SHAPE(b);s.SetShape(pcb.SHAPE_T_RECT);s.SetStart(pcb.VECTOR2I(pcb.FromMM(x1),pcb.FromMM(y1)));s.SetEnd(pcb.VECTOR2I(pcb.FromMM(x2),pcb.FromMM(y2)));s.SetLayer(pcb.Edge_Cuts);b.Add(s)
    rect(0,0,width,height)
    footprints=[]
    # Fixed interfaces are placed first. Non-fixed parts use a conservative free grid on main board.
    stackholes=[(4.5,44),(68,24),(4.5,107),(69,107)]
    holes=stackholes+([(7.5,3),(width-7.5,3),(7.5,height-3),(width-7.5,height-3)] if front else [])
    occupied=[(x-3,y-3,x+3,y+3) for x,y in holes]
    def bbox(fp):
        bb=fp.GetBoundingBox(False,False)
        return tuple(pcb.ToMM(v) for v in (bb.GetX(),bb.GetY(),bb.GetRight(),bb.GetBottom()))
    def overlaps(a,b,margin=.5):return a[0]<b[2]+margin and a[2]>b[0]-margin and a[1]<b[3]+margin and a[3]>b[1]-margin
    for c in sorted(components,key=lambda x:x['xy'] is None):
        fp=loadfp(c)
        pn={str(n):v for n,_,v in c['pins']};actual={p.GetNumber() for p in fp.Pads()}
        assert set(pn).issubset(actual),(c['ref'],set(pn)-actual)
        for pad in fp.Pads():
            net=pn.get(pad.GetNumber())
            if net:pad.SetNet(nets[net])
        if not c['xy']:
            placed=False
            for y in range(7,88,5):
                for x in range(6,63,5):
                    fp.SetPosition(pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y)));bb=bbox(fp)
                    if bb[0]>=2 and bb[2]<=width-2 and bb[1]>=2 and bb[3]<=height-2 and not any(overlaps(bb,o) for o in occupied):
                        placed=True;break
                if placed:break
            if not placed:raise RuntimeError('No placement for '+c['ref'])
        occupied.append(bbox(fp))
        try:fp.SetPath(pcb.KIID_PATH('/'+rid+'/'+uid(name+c['ref'])))
        except Exception:pass
        b.Add(fp);footprints.append(fp)
    for i,(x,y) in enumerate(holes):
        hole=loadfp(dict(ref='H'+str(i+1),value='M3',fp='MountingHole:MountingHole_3.2mm_M3',xy=(x,y),rot=0,back=False));b.Add(hole)
    labels=[(40,8,'NICOSYNTH PERFORMANCE'),(40,12,'R01 - PROTOTYPE')]+([(19,10,'USB HOST'),(47,15,'MIDI OUT'),(27,53,'MENU'),(13,69,'MODE'),(26,69,'HOLD'),(39,69,'PLAY'),(52,69,'STOP'),(15,82,'CV 1'),(35,82,'CV 2'),(55,82,'CV 3'),(15,100,'CV 4'),(35,100,'CLK'),(55,100,'RESET')] if front else [])
    for x,y,t in labels:
        a=pcb.PCB_TEXT(b);a.SetText(t);a.SetTextSize(pcb.VECTOR2I(pcb.FromMM(1.2),pcb.FromMM(1.2)));a.SetTextThickness(pcb.FromMM(.18));a.SetPosition(pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y)));a.SetLayer(pcb.F_SilkS);b.Add(a)
    pcb.SaveBoard(str(ROOT/(name+'.kicad_pcb')),b)
for name,components,front in [('NS_PERFORMANCE_main',M,False),('NS_PERFORMANCE_front',F,True)]:
    rid=schematic(name,components);pcb_for(name,components,rid,front)
    with (ROOT/(name+'_netmap.csv')).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['Ref','Value','Footprint','Pin','Pin name','Net'])
        for c in components:
            for n,p,v in c['pins']:w.writerow([c['ref'],c['value'],c['fp'],n,p,v or 'NC'])
    print(name,len(components),'components')

(ROOT/'NSPerformance.kicad_sym').write_text('(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor) '+ ' '.join(LIB_SYMBOLS)+')\n')
(ROOT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "NSPerformance") (type "KiCad") (uri "${KIPRJMOD}/NSPerformance.kicad_sym") (options "") (descr "NicoSynth Performance pin-number blocks")))\n')
fp_libs=sorted({c['fp'].split(':')[0] for c in M+F}|{'MountingHole'})
(ROOT/'fp-lib-table').write_text('(fp_lib_table (version 7) '+ ' '.join(f'(lib (name "{lib}") (type "KiCad") (uri "${{KICAD10_FOOTPRINT_DIR}}/{lib}.pretty") (options "") (descr ""))' for lib in fp_libs)+')\n')
