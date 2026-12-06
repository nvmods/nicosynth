#!/usr/bin/env python3
"""Deterministic candidate PCB router. No native KiCad DRC; never release automatically.
Conservative raster clearance, through vias; independent geometric check below.
"""
import csv,math,heapq,re,uuid,json,sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.ndimage import maximum_filter
from shapely.geometry import Point,box,LineString
ROOT=Path(__file__).resolve().parents[1]; G=.254; W=.25; CLR=.20; VD=.60; DR=.30
LAY=['F.Cu','In1.Cu','In2.Cu','B.Cu']; Q=lambda s:json.dumps(str(s),ensure_ascii=False); F=lambda n:f'{n:.4f}'.rstrip('0').rstrip('.') or '0'
# geometry in mm relative to footprint origin. Actual pad centers retained.
def geometry(fp):
 name=fp.split(':')[-1]
 if 'SOIC-' in name:
  n=int(re.search(r'SOIC-(\d+)',name)[1]); wide='SOIC-24W' in name; x=5.4 if wide else 2.7; w=1.8 if wide else 1.55; length=15.4 if wide else (n//2-1)*1.27+1.0
  return [(i+1,(-x if i<n//2 else x),((i if i<n//2 else n-1-i)-(n//2-1)/2)*1.27,w,.60,0) for i in range(n)],(7.5 if wide else 3.9,length)
 if 'DIP-' in name:
  n=int(re.search(r'DIP-(\d+)',name)[1]);return [(i+1,0 if i<n//2 else 7.62,(i if i<n//2 else n-1-i)*2.54,1.8,1.8,.8) for i in range(n)],(10, (n//2-1)*2.54+3)
 if '0805' in name:return [(1,-.95,0,1.05,1.35,0),(2,.95,0,1.05,1.35,0)],(2.2,1.4)
 if '1206' in name:return [(1,-1.4,0,1.4,1.8,0),(2,1.4,0,1.4,1.8,0)],(3.2,1.8)
 if 'SOD-123' in name:return [(1,-1.65,0,1.05,1.2,0),(2,1.65,0,1.05,1.2,0)],(2.8,1.7)
 if 'CP_Elec_5x5.8' in name:return [(1,-1.5,0,2.1,1.6,0),(2,1.5,0,2.1,1.6,0)],(5.5,5.5)
 if 'C_Rect' in name:return [(1,0,0,1.8,1.8,.8),(2,5,0,1.8,1.8,.8)],(7.2,7.2)
 m=re.search(r'(?:PinHeader_|IDC-Header_)(\d)x(\d+)',name)
 if m:
  nx,ny=map(int,m.groups());return [(r*nx+c+1,c*2.54,r*2.54,1.7,1.7,1.0) for r in range(ny) for c in range(nx)],(nx*2.54+(6 if 'IDC' in name else 0),ny*2.54+(8 if 'IDC' in name else 0))
 raise ValueError('unsupported footprint '+fp)
def rect(x,y,w,h):return box(x-w/2,y-h/2,x+w/2,y+h/2)
def cells(x,y):return round(x/G),round(y/G)
def pos(x,y):return x*G,y*G

def placement(board,parts):
 # mm, no rotation. Capacitors by the relevant IC; layout intentionally generous.
 if board=='carte_analogique':
  fixed={'J1':(5,5),'J2':(5,22),'J3':(66,5),'J4':(66,20),'U1':(30,18),'U2':(44,18),'U3':(30,37),'U4':(48,38),'U5':(13,33),'U6':(58,18),'C1':(50,5),'C90':(14,5),'C91':(23,5)}
  # critical integration caps beside virtual ground pins. Other passives grouped by circuit.
  fixed.update({'C2':(20,12),'C3':(39,13),'C4':(20,20),'C5':(39,17),'C6':(20,28),'C7':(39,22),'C8':(21,37),'C9':(39,37),'D1':(54,25),'D2':(60,25),'D3':(21,46),'D4':(27,46),'C12':(25,11),'C13':(35,25),'C14':(39,9),'C15':(49,25),'C16':(24,30),'C17':(35,43),'C18':(43,31),'C19':(53,45),'C20':(53,10),'C21':(62,24),'C22':(13,28),'C23':(13,39)})
  # resistors in local groups, unused grid slots selected automatically below.
  anchors={}
  for i in range(1,35):anchors['R'+str(i)]=( (43,8) if i<=4 else (26,19) if i<=10 else (33,32) if i<=22 else (46,34) if i<=29 else (14,34))
  return fixed,anchors,78,58
 if board=='tranche':
  fixed={'J1':(6,10),'J2':(23,8),'J3':(81,5),'J4':(6,67),'J5':(81,67),'U1':(62,26),'U2':(30,23),'U3':(26,73),'U4':(60,73),'FB1':(17,5),'FB2':(17,13),'C1':(23,24),'C3':(23,31),'C7':(35,32),'C5':(62,15),'C6':(35,16),'C24':(26,64),'C33':(60,64)}
  anchors={}
  for i in range(1,37):anchors['R'+str(i)]=(33,10) if i<=4 else (72,8+(i-5)*2.54) if i<=20 else (15,67+(i-21)*2.54) if i<=28 else (70,67+(i-29)*2.54)
  for i in range(8,24):anchors['C'+str(i)]=(75,8+(i-8)*2.54)
  for i in range(25,33):anchors['C'+str(i)]=(20,67+(i-25)*2.54)
  return fixed,anchors,91,99
 if board=='sequenceur':
  return {'J1':(5,5),'J2':(52,5),'J3':(61,5),'J4':(70,5),'U1':(17,13),'U2':(31,8),'C1':(17,5),'C2':(42,8),'C3':(42,35),'RSET':(23,25)}, {},78,43
 raise ValueError(board)

def route(board):
 lay=['F.Cu','In2.Cu','In3.Cu','B.Cu'] if board=='carte_analogique' else LAY
 d=ROOT/'kicad'/board; rows=list(csv.DictReader((d/f'{board}_components.csv').open(encoding='utf-8-sig'),delimiter=';')); nr=list(csv.DictReader((d/f'{board}_nets.csv').open(encoding='utf-8-sig'),delimiter=';'))
 pn={(r['Reference'],int(r['Pin'])):r['Net'] for r in nr}; nets=sorted({n for n in pn.values() if n and n!='-'}); ids={n:i+1 for i,n in enumerate(nets)}
 # no-connect pad treated as unique obstacle, never routed
 fake=iter(range(len(nets)+1,len(nets)+1000)); fixed,anchors,bw,bh=placement(board,rows); nx=int(bw/G)+1;ny=int(bh/G)+1
 pads=[]; parts=[]; bodies=[]
 def mk(row,xy):
  x,y=xy; geo,body=geometry(row['Footprint']); name=row['Footprint'].split(':')[-1]
  if 'PinHeader' in name or 'IDC' in name:
   xs=[p[1] for p in geo];ys=[p[2] for p in geo]; cx=x+(max(xs)+min(xs))/2;cy=y+(max(ys)+min(ys))/2
  elif 'DIP' in name:cx=x+3.81;cy=y+(len(geo)//2-1)*1.27
  elif 'C_Rect' in name:cx=x+2.5;cy=y
  else:cx=x;cy=y
  # body bounds include all pads and half-mm component gap
  b=box(min(cx-body[0]/2,min(x+p[1]-p[3]/2 for p in geo))-.30,min(cy-body[1]/2,min(y+p[2]-p[4]/2 for p in geo))-.30,max(cx+body[0]/2,max(x+p[1]+p[3]/2 for p in geo))+.30,max(cy+body[1]/2,max(y+p[2]+p[4]/2 for p in geo))+.30)
  return geo,b
 def install(row,xy):
  if board in ('tranche','cvio'):xy=tuple(round(z/G)*G for z in xy)
  geo,b=mk(row,xy)
  if not box(1,1,bw-1,bh-1).contains(b) or any(b.intersects(o) for o in bodies):return False
  bodies.append(b); parts.append((row,xy,geo,b))
  x,y=xy
  for num,dx,dy,w,h,dr in geo:
   net=pn.get((row['Reference'],num),'');id=ids.get(net) or next(fake);px=x+dx;py=y+dy;pads.append(dict(ref=row['Reference'],num=num,x=px,y=py,w=w,h=h,dr=dr,id=id,net=net,geom=rect(px,py,w,h)))
  return True
 # fixed placements first; if overlap, fallback near target, not silently ignore.
 byref={r['Reference']:r for r in rows}
 for ref,xy in fixed.items():
  if ref in byref and not install(byref[ref],xy): anchors[ref]=xy
 used={p[0]['Reference'] for p in parts}
 for row in rows:
  ref=row['Reference']
  if ref in used:continue
  ax,ay=anchors.get(ref,(bw/2,bh/2)); candidates=[(x,y) for x in np.arange(3,bw-3,2.54) for y in np.arange(3,bh-3,2.54)];candidates.sort(key=lambda t:(t[0]-ax)**2+(t[1]-ay)**2)
  if not any(install(row,t) for t in candidates):raise RuntimeError('No placement '+ref)
 # arrays of centerlines and pad extents. obstacle masks conservative rectangle dilation.
 pc=np.zeros((4,ny,nx),np.int32); tc=np.zeros_like(pc); vc=np.zeros((ny,nx),np.int32); anypad=np.zeros((ny,nx),bool)
 def stamp(arr,x,y,w,h,id):
  ix0=max(0,math.ceil((x-w/2)/G-1e-8));ix1=min(nx-1,math.floor((x+w/2)/G+1e-8));iy0=max(0,math.ceil((y-h/2)/G-1e-8));iy1=min(ny-1,math.floor((y+h/2)/G+1e-8));arr[...,iy0:iy1+1,ix0:ix1+1]=id
 for p in pads:
  layers=range(4) if p['dr'] else [0]
  for l in layers:stamp(pc[l],p['x'],p['y'],p['w']+2*(W/2+CLR+.005),p['h']+2*(W/2+CLR+.005),p['id'])
  stamp(anypad,p['x'],p['y'],p['w']+2*(VD/2+CLR+.005),p['h']+2*(VD/2+CLR+.005),True)
 # Raster separation: pad expansion .10 + one grid .254 >= track radius .125 + .2 clearance.
 # Track spacing at least 2 grid steps .508; via spacing >= 4 grid steps .> .8.
 tracks=[];vias=[];failed=[];tree_nets={};touched=0
 def dilation(a,k):return maximum_filter(a,size=k,mode='constant',cval=0)
 def masks(id):
  badp=(pc!=0)&(pc!=id);badt=(tc!=0)&(tc!=id);badv=(vc!=0)&(vc!=id)
  tr=badp|dilation(badt,(1,3,3))|dilation(badv,5)[None,:,:]
  via=anypad|dilation(np.any(badt,axis=0),5)|dilation(badv,7)
  # keep copper from perimeter (>=1mm nominal)
  tr[:,:5,:]=True;tr[:,-5:,:]=True;tr[:,:,:5]=True;tr[:,:,-5:]=True;via[:5,:]=True;via[-5:,:]=True;via[:,:5]=True;via[:,-5:]=True
  return tr,via
 def padstart(p):
  x,y=cells(p['x'],p['y']);return [(l,y,x) for l in (range(4) if p['dr'] else [0])]
 def start(p):return p.get('access',padstart(p))
 # process small critical nets first, power/ground last.
 groups=defaultdict(list)
 for p in pads:
  if p['id']<=len(nets):groups[p['id']].append(p)
 order=sorted(groups,key=lambda i:(0 if board=='tranche' and nets[i-1] in ('SPI_MISO','SPI_MOSI','SPI_SCLK','IO_SHIFT_CLK') else 2 if nets[i-1] in ('GND','+12VA','-12VA','+3V3','+3V3_DIGI','+3V3_PATCH') else 1,len(groups[i]),i))
 def astar(starts,goals,tr,via):
  # choose nearest target point as A* heuristic; all tree points accepted.
  sx,sy=starts[0][2],starts[0][1]; target=min(goals,key=lambda t:abs(t[2]-sx)+abs(t[1]-sy));ty,tx=target[1:]
  h=lambda l,y,x:abs(y-ty)+abs(x-tx)
  todo=[];cost={};prev={}
  for st in starts:cost[st]=0;heapq.heappush(todo,(h(*st),0,st))
  it=0
  while todo:
   _,c,s=heapq.heappop(todo)
   if c!=cost.get(s):continue
   if s in goals:
    path=[s]
    while s in prev:s=prev[s];path.append(s)
    return path[::-1]
   l,y,x=s;it+=1
   if it>350000:break
   for ll,yy,xx,dc in [(l,y+1,x,1),(l,y-1,x,1),(l,y,x+1,1),(l,y,x-1,1)]+([(ll,y,x,18) for ll in range(4) if ll!=l] if not via[y,x] else []):
    z=(ll,yy,xx)
    if not(0<=xx<nx and 0<=yy<ny) or (tr[ll,yy,xx] and z not in goals):continue
    nc=c+dc
    if nc<cost.get(z,1e9):cost[z]=nc;prev[z]=s;heapq.heappush(todo,(nc+h(*z),nc,z))
  return None
 def seg(a,b,id):
  if a==b:return
  tracks.append((a,b,id))
 def commit(path,id):
  for l,y,x in path:tc[l,y,x]=id
  a=path[0];prev=a;direction=None
  for st in path[1:]:
   if st[0]!=prev[0]:
    seg(a,prev,id);l,y,x=st
    if vc[y,x]!=id:vias.append((x,y,id));vc[y,x]=id
    for ll in range(4):tc[ll,y,x]=id
    a=st;direction=None
   else:
    dr=(st[1]-prev[1],st[2]-prev[2])
    if direction is not None and dr!=direction:seg(a,prev,id);a=prev
    direction=dr
   prev=st
  seg(a,prev,id)
 # Escape SMD pads before long routes block access. Through vias outside pads.
 # Each short escape is itself a committed track, and is verified geometrically.
 from collections import deque
 fanout_fail=[]
 for p in pads:
  id=p['id']
  if p['dr'] or id not in groups or len(groups[id])<2:continue
  st=padstart(p)[0];_,sy,sx=st;tr,vm=masks(id)
  queue=deque([st]);prev={st:None};target=None
  while queue:
   t=queue.popleft();_,y,x=t
   if not vm[y,x] and not tr[0,y,x] and all(not tr[l,y,x] for l in range(4)) and vc[y,x]==0:
    target=t;break
   for yy,xx in ((y,x-1),(y,x+1),(y-1,x),(y+1,x)):
    z=(0,yy,xx)
    if abs(yy-sy)+abs(xx-sx)>15 or z in prev or not(0<=xx<nx and 0<=yy<ny) or tr[0,yy,xx]:continue
    prev[z]=t;queue.append(z)
  if target is None:fanout_fail.append((p['ref'],p['num']));continue
  path=[target]
  while prev[path[-1]] is not None:path.append(prev[path[-1]])
  path.reverse();_,y,x=target;path.append((2,y,x));commit(path,id);p['access']=[(l,y,x) for l in range(4)]
 print(board,'fanout failures',fanout_fail,flush=True)
 for id in order:
  ps=groups[id];tree=set(start(ps[0]));connected=[ps[0]];todo=ps[1:];tr,via=masks(id)
  while todo:
   p=min(todo,key=lambda p:min(abs(s[1]-t[1])+abs(s[2]-t[2]) for s in start(p)[:1] for t in tree));todo.remove(p)
   path=astar(start(p),tree,tr,via)
   if path is None:failed.append((nets[id-1],p['ref'],p['num']));continue
   commit(path,id);tree.update(path);tree.update(start(p));connected.append(p)
   for l,y,x in path:
    if vc[y,x]==id:tree.update((ll,y,x) for ll in range(4))
  tree_nets[id]=connected;touched+=len(connected)
  print(board,nets[id-1],len(connected),'/',len(ps),flush=True)
 # PCB export. Stub from grid center to exact pad center to guarantee connectivity.
 lines=['(kicad_pcb (version 20240108) (generator patchcore_router)', '(general (thickness 1.6))','(paper "A4")','(layers (0 "F.Cu" signal) (1 "In1.Cu" signal) (2 "In2.Cu" signal) (31 "B.Cu" signal) (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (47 "F.CrtYd" user "F.Courtyard") (49 "F.Fab" user) (35 "F.Paste" user))','(setup (pad_to_mask_clearance 0))']
 if board=='carte_analogique':lines[3]=lines[3].replace('(2 "In2.Cu" signal)', '(2 "In2.Cu" signal) (3 "In3.Cu" signal) (4 "In4.Cu" signal)')
 for n,id in ids.items():lines.append(f'(net {id} {Q(n)})')
 # schematic uuid linkage from symbol_instances
 sch=(d/f'{board}.kicad_sch').read_text();rootuid=re.search(r'\(uuid ([\w-]+)\)',sch)[1];uids={ref:uid for uid,ref in re.findall(r'\(path "/([\w-]+)" \(reference "([^"]+)"\)',sch)}
 for row,(x,y),geo,b in parts:
  ref=row['Reference'];lines.append(f'(footprint {Q(row["Footprint"])} (layer "F.Cu") (at {F(x)} {F(y)}) (tstamp {uuid.uuid4()}) (path "/{rootuid}/{uids[ref]}") (attr {"through_hole" if any(z[-1] for z in geo) else "smd"})')
  lines.append(f'(fp_text reference {Q(ref)} (at 0 -2) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))')
  lines.append(f'(fp_text value {Q(row["Value"])} (at 0 0) (layer "F.Fab") hide (effects (font (size .8 .8) (thickness .12))))')
  x0,y0,x1,y1=b.bounds;lines.append(f'(fp_rect (start {F(x0-x)} {F(y0-y)}) (end {F(x1-x)} {F(y1-y)}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))')
  # courtyard only; fab outline and pin1 marker
  lines.append(f'(fp_rect (start {F(x0-x+.30)} {F(y0-y+.30)}) (end {F(x1-x-.30)} {F(y1-y-.30)}) (stroke (width .10) (type default)) (fill none) (layer "F.Fab"))')
  for num,dx,dy,w,h,dr in geo:
   n=pn.get((ref,num),'');net=f'(net {ids[n]} {Q(n)})' if n in ids else '';shape='rect';typ='thru_hole' if dr else 'smd';layers='"*.Cu" "*.Mask"' if dr else '"F.Cu" "F.Paste" "F.Mask"';drill=f'(drill {F(dr)})' if dr else ''
   lines.append(f'(pad "{num}" {typ} {shape} (at {F(dx)} {F(dy)}) (size {F(w)} {F(h)}) {drill} (layers {layers}) {net})')
  lines.append(')')
 def exportseg(x0,y0,x1,y1,l,id):
  if abs(x0-x1)+abs(y0-y1)<1e-7:return
  lines.append(f'(segment (start {F(x0)} {F(y0)}) (end {F(x1)} {F(y1)}) (width {W}) (layer "{lay[l]}") (net {id}) (tstamp {uuid.uuid4()}))')
 for a,b,id in tracks:
  l,y,x=a;_,yy,xx=b;exportseg(*pos(x,y),*pos(xx,yy),l,id)
 for x,y,id in vias:lines.append(f'(via (at {F(x*G)} {F(y*G)}) (size {VD}) (drill {DR}) (layers "F.Cu" "B.Cu") (net {id}) (tstamp {uuid.uuid4()}))')
 for id,ps in tree_nets.items():
  if len(ps)<2:continue
  for p in ps:
   x,y=cells(p['x'],p['y']);exportseg(p['x'],p['y'],*pos(x,y),0,id)
 lines.append(f'(gr_rect (start 0 0) (end {bw} {bh}) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts"))')
 if 'GND' in ids:
  for layer in (['In1.Cu','In4.Cu'] if board=='carte_analogique' else ['In1.Cu']):lines.append(f'(zone (net {ids["GND"]}) (net_name "GND") (layer "{layer}") (tstamp {uuid.uuid4()}) (hatch edge 0.508) (connect_pads (clearance 0.25)) (min_thickness 0.25) (fill yes (thermal_gap 0.30) (thermal_bridge_width 0.35)) (polygon (pts (xy 0.7 0.7) (xy {bw-0.7} 0.7) (xy {bw-0.7} {bh-0.7}) (xy 0.7 {bh-0.7}))))')
 lines.append(')')
 (d/f'{board}.kicad_pcb').write_text('\n'.join(lines))
 # independent exact clearance audit (rectangular envelope for THT pads conservative).
 from shapely.strtree import STRtree
 violations=[]; minimum=99.
 for l in range(4):
  shapes=[];meta=[]
  for p in pads:
   if p['dr'] or l==0:shapes.append(p['geom']);meta.append((p['id'],f"{p['ref']}.{p['num']}"))
  for a,b,id in tracks:
   if a[0]==l:
    shapes.append(LineString([pos(a[2],a[1]),pos(b[2],b[1])]).buffer(W/2));meta.append((id,'track'))
  for x,y,id in vias:shapes.append(Point(*pos(x,y)).buffer(VD/2));meta.append((id,'via'))
  if l==0:
   for id,ps in tree_nets.items():
    if len(ps)<2:continue
    for p in ps:
     x,y=cells(p['x'],p['y']);a=(p['x'],p['y']);b=pos(x,y)
     if a!=b:shapes.append(LineString([a,b]).buffer(W/2));meta.append((id,'stub'))
  index=STRtree(shapes)
  for i,s in enumerate(shapes):
   for j in index.query(s.buffer(CLR+.01)):
    j=int(j)
    if j<=i or meta[i][0]==meta[j][0]:continue
    dist=s.distance(shapes[j]);minimum=min(minimum,dist)
    if dist<CLR-1e-6:violations.append((lay[l],meta[i],meta[j],round(dist,4)))
 report={'board':board,'size_mm':[bw,bh],'footprints':len(parts),'pads':len(pads),'nets':len(nets),'segments_grid':len(tracks),'vias':len(vias),'unrouted_pads':failed,'fanout_failed':fanout_fail,'clearance_violations':violations,'min_near_clearance_mm':minimum if minimum<99 else None,'copper_layers':6 if board=='carte_analogique' else 4,'native_kicad_drc':'NOT RUN','release':False}
 (d/'route_rc2_report.json').write_text(json.dumps(report,indent=2));print(json.dumps({**report,'clearance_violations':len(violations)}),flush=True)
if __name__=='__main__':
 for b in sys.argv[1:] or ['carte_analogique','sequenceur','tranche']:route(b)
