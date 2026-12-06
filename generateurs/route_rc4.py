#!/usr/bin/env python3
"""Deterministic candidate PCB router. No native KiCad DRC; never release automatically.
Conservative raster clearance, through vias; independent geometric check below.
"""
import csv,math,heapq,re,uuid,json,sys,os
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.ndimage import maximum_filter
from scipy.spatial import cKDTree
from shapely.geometry import Point,box,LineString
from numba import njit
ROOT=Path(__file__).resolve().parents[1]; G=.254; W=.25; CLR=.20; VD=.60; DR=.30
LAY=['F.Cu','In1.Cu','In2.Cu','B.Cu']; Q=lambda s:json.dumps(str(s),ensure_ascii=False); F=lambda n:f'{n:.4f}'.rstrip('0').rstrip('.') or '0'
# geometry in mm relative to footprint origin. Actual pad centers retained.
@njit(cache=True)
def fast_astar(starts, goals, tr, via, ty, tx, active):
    nl,ny,nx=tr.shape
    cost=np.full((nl,ny,nx),2147483647,np.int32)
    prev=np.full((nl,ny,nx),-1,np.int32)
    todo=[(np.int64(0),np.int64(0),np.int64(0))];todo.pop()
    for i in range(starts.shape[0]):
        l,y,x=starts[i]; cost[l,y,x]=0
        heapq.heappush(todo,(np.int64(abs(y-ty)+abs(x-tx)),np.int64(0),np.int64((l*ny+y)*nx+x)))
    iterations=0
    while len(todo)>0:
        _,c,k=heapq.heappop(todo);x=k%nx;y=(k//nx)%ny;l=k//(nx*ny)
        if c!=cost[l,y,x]:continue
        if goals[l,y,x]:
            path=[(l,y,x)]
            while prev[l,y,x]>=0:
                k=prev[l,y,x];x=k%nx;y=(k//nx)%ny;l=k//(nx*ny);path.append((l,y,x))
            return path[::-1]
        iterations+=1
        if iterations>2500000:break
        for m in range(4+nl):
            ll=l;yy=y;xx=x;dc=1
            if m==0: yy+=1
            elif m==1: yy-=1
            elif m==2: xx+=1
            elif m==3: xx-=1
            else:
                if via[y,x]:continue
                ll=m-4;dc=18
                if ll==l or not active[ll]:continue
            if xx<0 or xx>=nx or yy<0 or yy>=ny:continue
            if tr[ll,yy,xx] and not goals[ll,yy,xx]:continue
            nc=c+dc
            if nc<cost[ll,yy,xx]:
                cost[ll,yy,xx]=nc;prev[ll,yy,xx]=k
                heapq.heappush(todo,(np.int64(nc+abs(yy-ty)+abs(xx-tx)),np.int64(nc),np.int64((ll*ny+yy)*nx+xx)))
    return [(np.int64(-1),np.int64(-1),np.int64(-1))]
def geometry(fp):
 name=fp.split(':')[-1]
 if 'TSSOP-14' in name:
  return [(i+1,(-2.95 if i<7 else 2.95),((i if i<7 else 13-i)-3)*.65,1.45,.30,0) for i in range(14)],(4.4,5.0)
 if 'SOT-23' in name:
  n=6 if name.endswith('-6') else 5 if name.endswith('-5') else 3
  if n==3: v=[(1,-1.0,-.95,.85,.85,0),(2,-1.0,.95,.85,.85,0),(3,1.0,0,.85,.85,0)]
  else:
   v=[(i+1,-1.05,(i-1)*.95,.85,.65,0) for i in range(3)]
   v+=([(4,1.05,.95,.85,.65,0),(5,1.05,-.95,.85,.65,0)] if n==5 else [(4,1.05,.95,.85,.65,0),(5,1.05,0,.85,.65,0),(6,1.05,-.95,.85,.65,0)])
  return v,(2.9,3.0)
 if 'ESP32-S3-WROOM-1' in name:
  # Candidate land pattern: exact library comparison mandatory. 14 side intervals
  # include the skipped pitch visible on the manufacturer drawing.
  v=[(i+1,-8.75, -5.26+i*1.27,1.5,.9,0) for i in range(14)]
  v += [(15+i,(i-5.5)*1.27,12.5,.9,1.5,0) for i in range(12)]
  v += [(27+i,8.75,11.25-i*1.27,1.5,.9,0) for i in range(14)]
  v += [(41,-1.5,2.46,3.7,3.7,0)]
  return v,(18,25.5)
 if 'PATCHCORE_PJ301' in name:
  # logical pads 1=tip/physical 3; 2=sleeve/physical 1; 3=normal/physical 2
  return [(1,0,-4.92,2.5,2.3,1.8),(2,0,6.48,2.4,2.1,1.6),(3,0,3.38,2.5,2.3,1.8)],(9,10.5)
 if 'PATCHCORE_LED3' in name:return [(1,-1.27,0,1.65,1.65,.8),(2,1.27,0,1.65,1.65,.8)],(4,3.2)
 if 'PATCHCORE_Terminal' in name:
  n=int(name.split('_')[-1]);return [(i+1,(i-(n-1)/2)*2.54,0,1.9,1.9,1.0) for i in range(n)],(n*2.54,3)
 if 'PATCHCORE_Power' in name:
  n=int(name.split('_')[-1]);return [(i+1,i*5.08,0,3.2,3.2,1.4) for i in range(n)],(n*5.08,8)
 if 'PATCHCORE_USB_A' in name:
  return [(i+1,(i-1.5)*2.5,0,1.75,1.75,1.0) for i in range(4)]+[(5,-6.57,2.84,3.2,3.2,2.3),(6,6.57,2.84,3.2,3.2,2.3)],(15,15)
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
 # RC4 compact repeated cards; candidate mechanics.
 if board=='tranche':
  fixed={'J1':(5,8),'J2':(19,5),'J3':(93,5),'J4':(5,62),'J5':(93,67),'J6':(15,77),'J7':(30,77),'J8':(81,69),'J9':(45,82),'U1':(65,24),'U2':(30,24),'U3':(25,62),'U4':(60,63),'U5':(56,85),'U6':(80,87)}
  anchors={**{f'R{i}':(74,10+(i-5)*2.54) for i in range(5,21)},**{f'C{i}':(82,10+(i-8)*2.54) for i in range(8,24)},**{f'R{i}':(35,62) for i in range(21,29)},**{f'R{i}':(63,68) for i in range(29,37)}}
  for i in range(4):
   anchors[f'Q{i+1}']=(47+i*9,93);anchors[f'D{i+1}']=(78+i*5,51)
   anchors[f'R{40+4*i}']=(47+i*9,95);anchors[f'R{41+4*i}']=(47+i*9,98);anchors[f'R{42+4*i}']=(77+i*5,57);anchors[f'R{43+4*i}']=(77+i*5,60);anchors[f'C{36+i}']=(77+i*5,48)
  return fixed,anchors,100,100
 if board=='backplane':
  fixed={'U1':(22,18),'J3':(50,5),'J2':(74,5),'J4':(84,5),'J5':(94,5),'U2':(48,31),'U3':(65,31),'U4':(82,31),'U5':(100,31),'J31':(120,8)}
  for i in range(4):fixed[f'J{40+i}']=(12+i*43,57)
  for i in range(6,15):fixed[f'J{i}']=(10+(i-6)*14,113)
  a={**{f'R{i+5}':(15+(i//4)*43+(i%4)*4,48) for i in range(16)},'R25':(82,40),'R26':(85,40),'R1':(10,30),'R2':(12,35),'R3':(15,35),'R4':(18,35)};return fixed,a,185,165
 if board=='distribution':
  return {'J1':(8,10),**{f'J{i+2}':(28+i*20,18) for i in range(4)},'C1':(32,72),'C2':(65,72)}, {},100,85
 if board=='panel_universel':
  fixed={'J1':(5,5),'J2':(95,5),'J3':(95,42),'J4':(5,65)}
  for i in range(12):fixed[f'RV{i+1}']=(19+i%4*19,10+i//4*9)
  for i in range(8):fixed[f'SW{i+1}']=(19+i%4*19,39+i//4*8)
  for i in range(4):fixed[f'JI{i+1}']=(20+i*19,62);fixed[f'JO{i+1}']=(20+i*19,83);fixed[f'DOUT{i+1}']=(20+i*19,94)
  return fixed,{},100,100
 if board=='panel_faders':
  return {**{f'J{i+1}':(12+i*22,10) for i in range(4)},**{f'RV{i+1}':(12+i*22,75) for i in range(4)}},{},90,85
 if board=='panel_steps':
  fixed={'J20':(95,10)}
  for i in range(8):
   x=13+i%4*22;y=8+i//4*43
   fixed[f'RV{i+1}']=(x,y);fixed[f'J{i+1}']=(x,y+8);fixed[f'SW{i+1}']=(x,y+16);fixed[f'J{10+i}']=(x,y+24);fixed[f'D{i+1}']=(x,y+32)
  return fixed,{},100,90
 if board=='panel_cv_reel':
  fixed={}
  for i in range(8):
   x=12+i%4*22;y=13+i//4*35;fixed[f'CV{i+1}']=(x,y);fixed[f'J{i+1}']=(x,y+12)
  return fixed,{},90,72
 # mm, no rotation. Capacitors by the relevant IC; layout intentionally generous.
 if board=='carte_analogique':
  fixed={'J1':(5,5),'J2':(5,22),'J3':(66,5),'J4':(66,20),'U1':(30,18),'U2':(44,18),'U3':(30,37),'U4':(48,38),'U5':(13,33),'U6':(58,18),'C1':(50,5),'C90':(14,5),'C91':(23,5)}
  # critical integration caps beside virtual ground pins. Other passives grouped by circuit.
  fixed.update({'C2':(20,12),'C3':(39,13),'C4':(20,20),'C5':(39,17),'C6':(20,28),'C7':(39,22),'C8':(21,37),'C9':(39,37),'D1':(54,25),'D2':(60,25),'D3':(21,46),'D4':(27,46),'C12':(25,11),'C13':(35,25),'C14':(39,9),'C15':(49,25),'C16':(24,30),'C17':(35,43),'C18':(43,31),'C19':(53,45),'C20':(53,10),'C21':(62,24),'C22':(13,28),'C23':(13,39)})
  # resistors in local groups, unused grid slots selected automatically below.
  anchors={}
  for i in range(1,35):anchors['R'+str(i)]=( (43,8) if i<=4 else (26,19) if i<=10 else (33,32) if i<=22 else (46,34) if i<=29 else (14,34))
  return fixed,anchors,85,65
 if board=='tranche':
  fixed={'J1':(6,10),'J2':(23,8),'J3':(81,5),'J4':(6,67),'J5':(81,67),'U1':(62,26),'U2':(30,23),'U3':(26,73),'U4':(60,73),'FB1':(17,5),'FB2':(17,13),'C1':(23,24),'C3':(23,31),'C7':(35,32),'C5':(62,15),'C6':(35,16),'C24':(26,64),'C33':(60,64)}
  anchors={}
  for i in range(1,37):anchors['R'+str(i)]=(33,10) if i<=4 else (72,8+(i-5)*2.54) if i<=20 else (15,67+(i-21)*2.54) if i<=28 else (70,67+(i-29)*2.54)
  for i in range(8,24):anchors['C'+str(i)]=(75,8+(i-8)*2.54)
  for i in range(25,33):anchors['C'+str(i)]=(20,67+(i-25)*2.54)
  return fixed,anchors,91,99
 if board=='sequenceur':
  return {'J1':(5,5),'J2':(52,5),'J3':(61,5),'J4':(70,5),'U1':(17,13),'U2':(31,8),'C1':(17,5),'C2':(42,8),'C3':(42,35),'RSET':(23,25)}, {},78,43
 if board=='cvio':
  return {'J1':(5,8),'J2':(17,8),'J3':(26,8),'J4':(36,8),'J5':(47,8),'U1':(27,30),'U2':(45,30),'U3':(26,52),'U4':(49,52)}, {},90,85
 if board=='looper_rp2350':
  return {'J1':(5,5),'J2':(15,5),'J3':(26,5),'J4':(37,5),'J5':(48,5),'J6':(22,27),'U1':(31,35),'U2':(63,38),'J7':(85,7),'J8':(6,42),'J9':(96,6),'J10':(109,6),'J11':(109,48),'C12':(61,26),'C13':(66,51),'C2':(27,28),'C4':(36,27)}, {'R17':(54,34),'R18':(54,39),'R19':(56,44),'R20':(59,49),'R21':(65,49),'R22':(70,49),'R23':(71,34),'R24':(71,39),'R25':(74,44),'R26':(75,49),'R27':(80,49),'R28':(85,49)},120,85
 if board=='usb_launchpad':
  return {'J1':(5,8),'U1':(15,13),'U2':(25,20),'J2':(38,20),'C1':(15,7),'C2':(20,7),'C3':(22,13),'C4':(35,8),'R1':(10,21),'R2':(33,14)}, {},52,35
 if board=='face_maitre':
  return {'J1':(5,7),'J2':(27,7),'J6':(64,7),'J7':(77,7),'J8':(95,7),'J9':(5,60),'J10':(30,60),'SW9':(53,61),'RV1':(14,29),'RV2':(42,29),'J3':(20,50),'J4':(33,50),'J5':(47,50),'C1':(14,35),'C2':(42,35),'C5':(14,40),'C6':(42,40),'R1':(26,42),'R2':(26,46),'R3':(48,42),'R4':(48,46),'SW1':(83,42),'SW2':(64,46),'SW3':(64,51),'SW4':(73,51),'SW5':(82,51),'SW6':(91,51),'SW7':(100,51),'SW8':(100,46),'C3':(31,8),'C4':(36,8),'R5':(70,65),'D1':(76,65)}, {},112,76
 if board=='backplane':
  fixed={'U1':(24,18),'J3':(50,5),'J2':(74,5),'J4':(84,5),'J5':(94,5),'U2':(120,15),'U3':(138,15),'U4':(156,15),'U5':(174,15),'J31':(215,10)}
  for i in range(16):fixed['J'+str(15+i)]=(9+(i%8)*29,58+(i//8)*62)
  for i in range(6,15):fixed['J'+str(i)]=(15+(i-6)*23,188)
  a={'C1':(39,14),'C2':(39,20),'C3':(12,21),'C4':(65,13),'C5':(88,15),'C6':(99,15),'C7':(120,7),'C8':(138,7),'C9':(156,7),'C10':(174,7),'FB1':(80,14),'FB2':(98,20),'R1':(12,17),'R2':(12,29),'R3':(39,30),'R4':(39,33),'R37':(39,37),'R38':(39,41),'R39':(84,181),'R40':(103,182),'R41':(109,182),'R42':(12,34),'R43':(12,38),'R44':(209,181),'SW1':(12,44),'SW2':(12,49),'J1':(5,8)}
  for i in range(5,21):a['R'+str(i)]=(115+(i-5)//4*10,28+(i-5)%4*4)
  for i in range(21,27):a['R'+str(i)]=(157+(i-21)%2*6,28+(i-21)//2*5)
  for i in range(27,37):
   a['R'+str(i)]=(181+(i-27)%5*6,28+(i-27)//5*9);a['C'+str(i-16)]=(181+(i-27)%5*6,32+(i-27)//5*9)
  return fixed,a,240,225
 if board=='facade_patch':
  # Place by register / channel, not the previous dense generic central cluster.
  # 5 source groups + 8 destination groups, each group with its local decoupling.
  fixed={'J1':(5,5),'C1':(14,7),'C2':(19,7),'R1':(245,14),'R2':(19,15)};anchors={}
  # 5 columns, 3 rows, 45 x 60 mm per register group. Channel rows are split left/right.
  for g in range(13):
   x=28+g%5*45;y=13+g//5*63;cx=x+18;cy=y+24
   fixed['U'+str(g+1)]=(cx,cy);fixed['C'+str(g+3)]=(cx,cy-10)
   for b in range(8):
    n=(g if g<5 else g-5)*8+b;side=-1 if b<4 else 1;yy=y+5+(b%4)*13
    if g<5 and n<36:
     fixed['R'+str(3+2*n)]=(cx+side*15,yy)
     fixed['Q'+str(n+1)]=(cx+side*9,yy)
     fixed['R'+str(4+2*n)]=(cx+side*7,yy+4)
    if g>=5 and n<57:
     fixed['R'+str(75+2*n)]=(cx+side*16,yy)
     fixed['D'+str(37+n)]=(cx+side*10,yy)
     fixed['R'+str(76+2*n)]=(cx+side*9,yy+4)
     fixed['C'+str(16+n)]=(cx+side*15,yy+4)
  for i in range(16):fixed['J'+str(200+i)]=(5 if i<8 else 253,8+(i%8)*27)
  return fixed,anchors,266,233
 # fixed locations and board extent supplied by facade generator
 if board.startswith('panel_'):
  cfg=json.loads((ROOT/'kicad'/board/'placement.json').read_text());return cfg['fixed'],cfg.get('anchors',{}),*cfg['size']
 raise ValueError(board)

def route(board):
 global G,W,CLR
 # Four layers max, three routing layers on VCF (In1 solid GND target).
 # Simple passive panels and sequencer use two layers, others four.
 G=.127 if board in ('usb_launchpad','looper_rp2350','cvio') else .254
 W=.20 if G==.127 else .25; CLR=.20
 two=board.startswith('panel_') or board in ('usb_launchpad','face_maitre','distribution')
 if os.environ.get('RC3_FORCE4')=='1':two=False
 active=np.array([True,not two,not two,True],dtype=np.bool_)
 # Reserve inner ground layer for filter and heavy interconnect. GND can use this layer.
 reserve=not two and board in ('carte_analogique','backplane','facade_patch') and os.environ.get('RC3_ALL_LAYERS')!='1'
 if reserve:active[1]=False
 lay=LAY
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
  elif 'PATCHCORE_PJ301' in name:cx=x;cy=y-.75
  else:cx=x;cy=y
  # body bounds include all pads and half-mm component gap
  mg=.12 if 'PATCHCORE_PJ301' in name else .30
  b=box(min(cx-body[0]/2,min(x+p[1]-p[3]/2 for p in geo))-mg,min(cy-body[1]/2,min(y+p[2]-p[4]/2 for p in geo))-mg,max(cx+body[0]/2,max(x+p[1]+p[3]/2 for p in geo))+mg,max(cy+body[1]/2,max(y+p[2]+p[4]/2 for p in geo))+mg)
  return geo,b
 def install(row,xy):
  if board in ('tranche','cvio','looper_rp2350','usb_launchpad','backplane'):xy=tuple(round(z/G)*G for z in xy)
  geo,b=mk(row,xy)
  if not box(1,1,bw-1,bh-1).contains(b) or any(b.intersects(o) for o in bodies):return False
  bodies.append(b); parts.append((row,xy,geo,b))
  x,y=xy
  for num,dx,dy,w,h,dr in geo:
   net=pn.get((row['Reference'],num),'');id=ids.get(net) or next(fake);px=x+dx;py=y+dy;pads.append(dict(ref=row['Reference'],num=num,x=px,y=py,w=w,h=h,dr=dr,id=id,net=net,geom=rect(px,py,w,h)))
  return True
 # mechanical mounting holes, if present, with copper clearance (round prototype holes,
 # slot geometry remains in mechanical CSV). Avoid placing components into the hole.
 mh=[]
 if board.startswith('panel_') and (d/'mecanique.csv').exists():
  for rr in csv.DictReader((d/'mecanique.csv').open(encoding='utf-8-sig'),delimiter=';'):
   if rr['Type']=='mount':
    xx,yy=float(rr['X_mm']),float(rr['Y_mm']);mh.append((xx,yy));bodies.append(box(xx-3.1,yy-2.0,xx+3.1,yy+2.0))
 # fixed placements first; if overlap, fallback near target, not silently ignore.
 byref={r['Reference']:r for r in rows}
 for ref,xy in fixed.items():
  if ref in byref and not install(byref[ref],xy):
   if board.startswith('panel_'):raise RuntimeError('fixed placement collision '+ref)
   anchors[ref]=xy
 used={p[0]['Reference'] for p in parts}
 all_candidates=[(x,y) for x in np.arange(3,bw-3,2.54) for y in np.arange(3,bh-3,2.54)]
 for row in rows:
  ref=row['Reference']
  if ref in used:continue
  ax,ay=anchors.get(ref,(bw/2,bh/2)); candidates=list(all_candidates);candidates.sort(key=lambda t:(t[0]-ax)**2+(t[1]-ay)**2)
  if not any(install(row,t) for t in candidates):raise RuntimeError('No placement '+ref)
 # arrays of centerlines and pad extents. obstacle masks conservative rectangle dilation.
 pc=np.zeros((4,ny,nx),np.int32); tc=np.zeros_like(pc); vc=np.zeros((ny,nx),np.int32); anypad=np.zeros((ny,nx),bool)
 def stamp(arr,x,y,w,h,id):
  ix0=max(0,math.ceil((x-w/2)/G-1e-8));ix1=min(nx-1,math.floor((x+w/2)/G+1e-8));iy0=max(0,math.ceil((y-h/2)/G-1e-8));iy1=min(ny-1,math.floor((y+h/2)/G+1e-8));
  view=arr[...,iy0:iy1+1,ix0:ix1+1]
  if arr.dtype==np.int32:
   view[:]=np.where((view==0)|(view==id),id,-1)
  else:view[:]=id
 for p in pads:
  layers=range(4) if p['dr'] else [0]
  for l in layers:stamp(pc[l],p['x'],p['y'],p['w']+2*(W/2+CLR+.015),p['h']+2*(W/2+CLR+.015),p['id'])
  stamp(anypad,p['x'],p['y'],p['w']+2*(VD/2+CLR+.015),p['h']+2*(VD/2+CLR+.015),True)
 # Reserve actual jack barrel NPTH and ESP antenna area on every copper layer.
 keep=np.zeros((ny,nx),bool)
 for xx,yy in mh:stamp(keep,xx,yy,6.6,4.4,True)
 for row,(x,y),geo,b in parts:
  if 'PATCHCORE_PJ301' in row['Footprint']:stamp(keep,x,y,3.8,3.8,True)
  if 'ESP32-S3-WROOM-1' in row['Footprint']:stamp(keep,x,y-9.75,19,6,True)
 # Raster separation: pad expansion .10 + one grid .254 >= track radius .125 + .2 clearance.
 # Track spacing at least 2 grid steps .508; via spacing >= 4 grid steps .> .8.
 tracks=[];vias=[];failed=[];tree_nets={};touched=0
 def dilation(a,k):return maximum_filter(a,size=k,mode='constant',cval=0)
 def masks(id):
  badp=(pc!=0)&(pc!=id);badt=(tc!=0)&(tc!=id);badv=(vc!=0)&(vc!=id)
  kt=2*math.ceil((W+CLR)/G-1e-8)-1;kv=2*math.ceil((VD/2+W/2+CLR)/G-1e-8)-1;k2=2*math.ceil((VD+CLR)/G-1e-8)-1
  tr=badp|dilation(badt,(1,kt,kt))|dilation(badv,kv)[None,:,:]|keep[None,:,:]
  via=anypad|dilation(np.any(badt,axis=0),kv)|dilation(badv,k2)|keep
  # keep copper from perimeter (>=1mm nominal)
  tr[:,:5,:]=True;tr[:,-5:,:]=True;tr[:,:,:5]=True;tr[:,:,-5:]=True;via[:5,:]=True;via[-5:,:]=True;via[:,:5]=True;via[:,-5:]=True
  return tr,via
 def padstart(p):
  x,y=cells(p['x'],p['y']);return [(l,y,x) for l in (range(4) if p['dr'] else [0]) if active[l]]
 def start(p):return p.get('access',padstart(p))
 # process small critical nets first, power/ground last.
 groups=defaultdict(list)
 for p in pads:
  if p['id']<=len(nets):groups[p['id']].append(p)
 priority=os.environ.get('RC3_PRIORITY','').split(',')
 def sortkey(i):
  n=nets[i-1]
  if reserve and n=='GND':return (0,0,i)
  if n in priority:return (-1,priority.index(n),i)
  if board=='facade_patch' and (n.startswith('SRC_GATE') or n.startswith('DST_LOGIC') or n.startswith('SRC_DRAIN')):return (1,len(groups[i]),i)
  if board in ('backplane','facade_patch','distribution') and len(groups[i])>=4:return (0,-len(groups[i]),i)
  if n in ('GND','+12VA','-12VA','+3V3','+3V3_DIGI','+3V3_PATCH'):return (4,len(groups[i]),i)
  return (3,len(groups[i]),i)
 order=sorted(groups,key=sortkey)
 def astar(starts,goals,tr,via):
  sx,sy=starts[0][2],starts[0][1]; target=min(goals,key=lambda t:abs(t[2]-sx)+abs(t[1]-sy));ty,tx=target[1:]
  # Limit search to expanding bounding rectangles around all tree points.
  for margin in (30,85,200,10000):
   yy=[t[1] for t in goals]+[t[1] for t in starts];xx=[t[2] for t in goals]+[t[2] for t in starts]
   y0=max(0,min(yy)-margin);y1=min(ny,max(yy)+margin+1);x0=max(0,min(xx)-margin);x1=min(nx,max(xx)+margin+1)
   goalmask=np.zeros((4,y1-y0,x1-x0),np.bool_)
   for l,y,x in goals:
    if active[l]:goalmask[l,y-y0,x-x0]=True
   ss=np.array([(l,y-y0,x-x0) for l,y,x in starts if active[l]],np.int64)
   path=fast_astar(ss,goalmask,tr[:,y0:y1,x0:x1],via[y0:y1,x0:x1],ty-y0,tx-x0,active)
   if path[0][0]>=0:return [(l,y+y0,x+x0) for l,y,x in path]
   if y0==0 and x0==0 and y1==ny and x1==nx:break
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
  path.reverse();_,y,x=target;path.append((3,y,x));commit(path,id);p['access']=[(l,y,x) for l in range(4) if active[l]]
 print(board,'fanout failures',fanout_fail,flush=True)
 for id in order:
  ps=groups[id];isground=reserve and nets[id-1]=='GND';active[1]=isground or (not two and not reserve)
  # For dedicated ground plane, all ground pads have escape vias or are through-hole.
  # Only the plane is used for inter-pad ground routes, leaving other layers free.
  saved=active.copy()
  if isground:
   active[:]=False;active[1]=True
  def access(p):
   if isground:
    if p.get('access'):return [(1,p['access'][0][1],p['access'][0][2])]
    if p['dr']:return [(1,*cells(p['x'],p['y'])[::-1])]
    # no fanout => permit F.Cu access too
    active[0]=True;return padstart(p)
   return [z for z in start(p) if active[z[0]]]
  # fanout accesses computed while ground plane disabled, but via connects all layers.
  starts=[access(p) for p in ps]
  tree=set(starts[0]);connected=[ps[0]];todo=ps[1:];tr,via=masks(id)
  while todo:
   near=cKDTree([(z[1],z[2]) for z in tree]);pts=np.array([access(p)[0][1:] for p in todo]);dd,_=near.query(pts,p=1);p=todo.pop(int(np.argmin(dd)))
   path=astar(access(p),tree,tr,via)
   if path is None:failed.append((nets[id-1],p['ref'],p['num']));continue
   commit(path,id);tree.update(path);tree.update(access(p));connected.append(p)
   for l,y,x in path:
    if vc[y,x]==id:tree.update((ll,y,x) for ll in range(4) if active[ll])
  tree_nets[id]=connected;touched+=len(connected)
  active[:]=saved
  print(board,nets[id-1],len(connected),'/',len(ps),flush=True)
 # PCB export. Stub from grid center to exact pad center to guarantee connectivity.
 lines=['(kicad_pcb (version 20240108) (generator patchcore_router)', '(general (thickness 1.6))','(paper "A4")','(layers (0 "F.Cu" signal) (1 "In1.Cu" signal) (2 "In2.Cu" signal) (31 "B.Cu" signal) (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (47 "F.CrtYd" user "F.Courtyard") (49 "F.Fab" user) (35 "F.Paste" user))','(setup (pad_to_mask_clearance 0))']
 if two:lines[3]=lines[3].replace('(1 "In1.Cu" signal) (2 "In2.Cu" signal) ','')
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
  if 'PATCHCORE_PJ301' in row['Footprint']:
   lines.append('(pad "" np_thru_hole circle (at 0 0) (size 3 3) (drill 3) (layers "*.Cu" "*.Mask"))')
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
 for xx,yy in mh:
  # PCB-mounted mechanical support requires exact mounting alignment; preliminary round NPTH.
  lines.append(f'(footprint "PATCHCORE:NPTH_M3_CANDIDATE" (layer "F.Cu") (at {F(xx)} {F(yy)}) (attr exclude_from_pos_files exclude_from_bom) (fp_text reference "MH" (at 0 -2) (layer "F.SilkS") hide (effects (font (size .8 .8) (thickness .12)))) (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask")))')
 lines.append(f'(gr_rect (start 0 0) (end {bw} {bh}) (stroke (width .05) (type default)) (fill none) (layer "Edge.Cuts"))')
 if board=='backplane':
  for row,(x,y),geo,b in parts:
   if 'ESP32-S3-WROOM-1' in row['Footprint']:
    x0,y0,x1,y1=x-9.5,y-12.75,x+9.5,y-6.75
    lines.append(f'(zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu") (tstamp {uuid.uuid4()}) (hatch edge 0.508) (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed)) (polygon (pts (xy {F(x0)} {F(y0)}) (xy {F(x1)} {F(y0)}) (xy {F(x1)} {F(y1)}) (xy {F(x0)} {F(y1)}))))')
 if 'GND' in ids:
  for layer in (['B.Cu'] if two else ['In1.Cu']):lines.append(f'(zone (net {ids["GND"]}) (net_name "GND") (layer "{layer}") (tstamp {uuid.uuid4()}) (hatch edge 0.508) (connect_pads (clearance 0.25)) (min_thickness 0.25) (fill yes (thermal_gap 0.30) (thermal_bridge_width 0.35)) (polygon (pts (xy 0.7 0.7) (xy {bw-0.7} 0.7) (xy {bw-0.7} {bh-0.7}) (xy 0.7 {bh-0.7}))))')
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
 report={'board':board,'size_mm':[bw,bh],'footprints':len(parts),'pads':len(pads),'nets':len(nets),'segments_grid':len(tracks),'vias':len(vias),'unrouted_pads':failed,'fanout_failed':fanout_fail,'clearance_violations':violations,'min_near_clearance_mm':minimum if minimum<99 else None,'copper_layers':2 if two else 4,'ground_layer_reserved':reserve,'native_kicad_drc':'NOT RUN','release':False}
 (d/'route_rc3_report.json').write_text(json.dumps(report,indent=2));print(json.dumps({**report,'clearance_violations':len(violations)}),flush=True)
if __name__=='__main__':
 for b in sys.argv[1:] or ['carte_analogique','sequenceur','tranche']:route(b)
