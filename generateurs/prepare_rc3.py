#!/usr/bin/env python3
"""RC3: split logical patch into electronics and passive panel interfaces.
No unknown physical part is silently treated as a solderable footprint.
The front interfaces use terminal pads for unidentified panel hardware.
"""
from pathlib import Path
import csv,json,collections,shutil
import machine as M
from kigen import Sheet,part,conn,PARTS
from boards import PRO
ROOT=Path(__file__).resolve().parents[1];K=ROOT/'kicad'
# candidate custom footprints; no official library names for custom geometries
for n in range(2,25):
 conn('RC3_Conn_'+str(n),n,fp=f'Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical')
 part('RC3_Term_'+str(n),'J','Off-board organ: solder terminal row, not mechanical footprint',f'PATCHCORE:PATCHCORE_Terminal_{n}',[(i+1,str(i+1),'passive','L') for i in range(n)])
for n in (2,4):part('RC3_Power_'+str(n),'J','5.08 mm terminal block candidate',f'PATCHCORE:PATCHCORE_Power_{n}',[(i+1,str(i+1),'passive','L') for i in range(n)])
part('RC3_Jack','J','PJ301M-12 logical pins T/S/N (physical 3/1/2), confirm continuity on sample','PATCHCORE:PATCHCORE_PJ301M12',[(1,'TIP','passive','L'),(2,'SLEEVE','passive','L'),(3,'NORMAL','passive','L')])
part('RC3_LED','D','LED through-hole 3 mm candidate','PATCHCORE:PATCHCORE_LED3',[(1,'K','passive','L'),(2,'A','passive','L')])
part('RC3_USB','J','USB Type A candidate, exact drawing needed','PATCHCORE:PATCHCORE_USB_A',[(i+1,str(i+1),'passive','L') for i in range(6)])
# Some symbol definitions exist only when board functions run; call in temporary dir?
# import definitions from existing CSV and create generic pin declarations ONLY for modified boards
# Retain original library definitions for known components. Capture symbol pins from existing net CSV if not present.
def rows(board):
 d=K/board;return list(csv.DictReader((d/f'{board}_components.csv').open(encoding='utf-8-sig'),delimiter=';')),list(csv.DictReader((d/f'{board}_nets.csv').open(encoding='utf-8-sig'),delimiter=';'))
def read(board):
 cs,ns=rows(board);nets=collections.defaultdict(dict)
 for r in ns:nets[r['Reference']][int(r['Pin'])]=r['Net']
 return cs,nets
def save(sh,board):
 d=K/board;d.mkdir(exist_ok=True);sh.save(d/f'{board}.kicad_sch');(d/f'{board}.kicad_pro').write_text(PRO%board)
def existing(sh,r,ns):
 sym=r['Symbol'];assert sym in PARTS,sym
 # original footprint might be overridden by sheet-specific definition
 sh.place(sym,0,0,r['Value'],r['Reference'],ns)
def rebuild(board,replacements):
 # edit schematic component assignment rather than reconstruct library / pins.
 # Do not change pin order/net labels or UUID for existing parts. New custom footprint IDs
 # get substituted only on the placed symbol and component export.
 import re
 d=K/board;sch=d/f'{board}.kicad_sch';cs,ns=rows(board);s=sch.read_text()
 # lines each placed symbol and each symbol_instances on one line. Replace property in symbol line only.
 for r in cs:
  ref=r['Reference'];fp=replacements.get(ref)
  if fp is None:continue
  old=r['Footprint'];r['Footprint']=fp
  pat=r'(?m)^\(symbol \(lib_id[^\n]*\(property "Reference" "'+re.escape(ref)+r'"[^\n]*$'
  def fn(m):return re.sub(r'(\(property "Footprint" )"[^"\n]*"',lambda q:q[1]+json.dumps(fp),m[0],count=1)
  s,n=re.subn(pat,fn,s);assert n==1,(board,ref,n)
  pat2=r'(\(reference "'+re.escape(ref)+r'"\) \(unit 1\) \(value "(?:[^"\\]|\\.)*"\) \(footprint )"[^"\n]*"'
  s,n=re.subn(pat2,lambda m:m[1]+json.dumps(fp),s);assert n==1,(board,ref,n)
 sch.write_text(s)
 with (d/f'{board}_components.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=cs[0].keys(),delimiter=';');w.writeheader();w.writerows(cs)
# Preserve actual existing library pins for all unmodified boards.
rebuild('backplane',{'SW1':'PATCHCORE:PATCHCORE_Terminal_2','SW2':'PATCHCORE:PATCHCORE_Terminal_2','J2':'PATCHCORE:PATCHCORE_Power_2','J3':'PATCHCORE:PATCHCORE_Power_4'})
rebuild('usb_launchpad',{'J2':'PATCHCORE:PATCHCORE_USB_A'})
rebuild('cvio',{f'J{i}':'PATCHCORE:PATCHCORE_Terminal_3' for i in range(6,14)})
rebuild('face_maitre',{'RV1':'PATCHCORE:PATCHCORE_Terminal_3','RV2':'PATCHCORE:PATCHCORE_Terminal_3','SW1':'PATCHCORE:PATCHCORE_Terminal_5','SW9':'PATCHCORE:PATCHCORE_Power_4','J9':'PATCHCORE:PATCHCORE_Power_2','J10':'PATCHCORE:PATCHCORE_Power_2',**{f'J{i}':'PATCHCORE:PATCHCORE_Terminal_3' for i in (3,4,5)},**{f'SW{i}':'PATCHCORE:PATCHCORE_Terminal_2' for i in range(2,9)}})
# Replace 93 jack symbols and their 36 LEDs with panel connectors on a separate matrix PCB.
cs,ns=read('facade_patch');sh=Sheet('PATCHCORE RC3 - matrix electronics, separated from panels',rev='V4.5-RC3')
byref={r['Reference']:r for r in cs}
for r in cs:
 if r['Symbol'] in ('Jack_Mono_Switch','LED') or (r['Reference'].startswith('J') and 38<=int(r['Reference'][1:])<=51):continue
 existing(sh,r,ns[r['Reference']])
# preserve source and destination indices exactly; per panel connector order INs then OUTs, then ground
patch=[];didx=0
for i,t in enumerate(M.TRANCHES):
 ins=[f'DST{j:02d}_TIP' for j in range(didx,didx+len(t['ins']))];didx+=len(ins);outs=[f'SRC{j:02d}_TIP' for j in t['outs']];n=ins+outs+['GND','GND'];ref=f'J{200+i}';sh.place('RC3_Conn_'+str(len(n)),0,0,f'Panel {i:02} {t["name"]} patch',ref,{j+1:v for j,v in enumerate(n)});patch.append((ref,n,ins,outs))
sh.text('Connectors use exact panel tip mapping. Never connect real CV to logical patch. Source LEDs are now on panel, not this matrix PCB.',0,0)
save(sh,'facade_patch')
# Front panels: derive coordinates from the existing mechanical CSV. One PCB per panel,
# use solder terminal pads for pots, faders, switches (unknown exact package), direct-mount
# jack candidate and through-hole LEDs. Harnesses mate with J3/J4/J5, matrix J200..215.
# Map CV I/O physical jacks to separate per-jack connector; do not merge logic and CV nets.
mech=collections.defaultdict(list)
for r in csv.DictReader((ROOT/'faces_avant/percages_faces_avant.csv').open(),delimiter=';'):mech[r['Panneau']].append(r)
maprows=[];warnings=[]
for i,t in enumerate(M.TRANCHES):
 board='panel_'+t['key'].lower(); rs=mech[t['name']];sh=Sheet(f'PATCHCORE RC3 - {t["name"]} passive panel',rev='V4.5-RC3');fixed={}; anchors={}; holes=[]
 def xy(r):return float(r['X_mm']),float(r['Y_mm'])
 def add(sym,ref,value,nets,pt=None):
  sh.place(sym,0,0,value,ref,nets)
  if pt:fixed[ref]=list(pt)
 def anchor(sym,ref,value,nets,pt):
  add(sym,ref,value,nets);anchors[ref]=list(pt)
 def attach(ref,netnames,source,sourcepins=None,pt=None):
  anchor('RC3_Conn_'+str(len(netnames)),ref,source,{k+1:v for k,v in enumerate(netnames)},pt or (12,15))
  for k,v in enumerate(netnames):maprows.append([board,ref,k+1,v,source,(sourcepins or list(range(1,len(netnames)+1)))[k]])
 # use exact axis coordinates, terminals near axes (not on axes: mechanical offset to actual organ is unknown)
 faders=[r for r in rs if r['Type']=='fader'];pots=[r for r in rs if r['Type']=='pot'];switches=[r for r in rs if r['Type']=='switch'];inp=[r for r in rs if r['Type']=='jack_in'];outp=[r for r in rs if r['Type']=='jack_out'];leds=[r for r in rs if r['Type']=='led'];pwidth=max(float(r['X_mm']) for r in rs if r['Type']=='mount')+7.5
 if t['key']=='CVIO':
  pots.sort(key=lambda r:(float(r['Y_mm']),float(r['X_mm'])));switches.sort(key=lambda r:(float(r['Y_mm']),float(r['X_mm'])))
 controlrows=faders+pots;expected=len(t.get('faders',[]))+len(t.get('steps',[]))+len(t.get('pots',[]));assert len(controlrows)==expected,(board,len(controlrows),expected)
 names=M.controls(t)[:expected]
 for k,(r,name) in enumerate(zip(controlrows,names)):
  x,y=xy(r);ref='RV'+str(k+1);anchor('RC3_Term_3',ref,name[0]+' B10K terminals',{1:'GND',2:'CTRL_RAW'+str(k),3:'+3V3_PATCH'},(x,y+5 if r['Type']=='pot' else y+31))
 for k,r in enumerate(switches):
  assert k<8,(board,k)
  x,y=xy(r);anchor('RC3_Term_2',f'SW{k+1}',t['switches'][k] if k<len(t['switches']) else f'Step {k+1}',{1:f'SW{k}',2:'GND'},(x,y+4))
 # all J3 pins retained even unused; unused signal pins NC to reduce routing
 a=['+3V3_PATCH','GND']+[f'CTRL_RAW{k}' if k<expected else None for k in range(16)]+['+3V3_PATCH','GND']
 attach('J1',a,f'TR{i} J3',pt=(6,15));attach('J2',[f'SW{k}' if k<len(switches) else None for k in range(8)]+['GND','GND'],f'TR{i} J4',pt=(pwidth-8,20))
 pref,nn,ins,outs=patch[i];attach('J3',nn,'MATRIX '+pref,pt=(pwidth/2,112))
 for k,(r,n) in enumerate(zip(inp,ins)):
  assert len(inp)==len(ins);add('RC3_Jack',f'JI{k+1}',t['ins'][k][0],{1:n,2:'GND',3:None},xy(r))
 for k,(r,n) in enumerate(zip(outp,outs)):
  assert len(outp)==len(outs);add('RC3_Jack',f'JO{k+1}',n,{1:n,2:'GND',3:None},xy(r))
 # source LEDs are adjacent to output jacks; first 8 LEDs on sequencer panels are step LEDs
 nstep=len(t.get('steps',[]));assert len(leds)==nstep+len(outs),(board,len(leds),nstep,len(outs))
 if nstep:
  seg=['SEG_'+v for v in ['A','B','C','D','E','F','G','DP']];dig='DIG4' if t['key']=='SEQA' else 'DIG5';attach('J5',seg+[dig,dig],'SEQUENCEUR '+('J2' if t['key']=='SEQA' else 'J3'),pt=(pwidth-10,90))
  for k,r in enumerate(leds[:nstep]):anchor('RC3_LED',f'DSTEP{k+1}',f'Step {k+1}',{1:dig,2:seg[k]},xy(r))
 if outs:
  attach('J4',[f'LED{k}' if k<len(outs) else None for k in range(8)]+['GND','GND'],f'TR{i} J5',pt=(pwidth-10,115))
  for k,r in enumerate(leds[nstep:]):anchor('RC3_LED',f'DOUT{k+1}',f'Source LED {k+1}',{1:'GND',2:f'LED{k}'},xy(r))
 if t['key']=='CVIO':
  for k in range(4):
   for direc,r,ref in [('IN',[v for v in rs if v['Type']=='cv_physical_in'][k],6+2*k),('OUT',[v for v in rs if v['Type']=='cv_physical_out'][k],7+2*k)]:
    n=f'CV_{direc}{k}';j=f'CV{direc}{k+1}';add('RC3_Jack',j,f'{direc} {k+1} actual CV',{1:n,2:'GND',3:'GND' if direc=='IN' else None},xy(r));attach(f'JCV{ref}',[n,'GND','GND' if direc=='IN' else None],f'CVIO J{ref}',pt=(xy(r)[0]+7,xy(r)[1]))
 # mechanical drawing as exact reference, copper location for unverified controls remains tentative
 sh.text('Terminals for controls: actual pot/fader/switch footprints unknown; use short wires or replace with validated direct-mount parts. Check jack body depth, LED axes and fixing.',0,0)
 save(sh,board);(K/board/'placement.json').write_text(json.dumps({'size':[round(pwidth,2),175],'fixed':fixed,'anchors':anchors},indent=2));
 with (K/board/'mecanique.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=rs[0].keys(),delimiter=';');w.writeheader();w.writerows(rs)
with (ROOT/'docs'/'CABLAGE_FACADES_RC3.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f,delimiter=';');w.writerow(['PCB facade','Connecteur','Broche','Net','Vers','Broche distante']);w.writerows(maprows)
print('RC3: matrix connectorized, 16 panel schemas, mapping',len(maprows),'pins')
