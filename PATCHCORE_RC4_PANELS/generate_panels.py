#!/usr/bin/env python3
"""Panelisation RC4 : conserver le cuivre, isoler les réseaux, produire des contours et NPTH.
Usage: python generate_panels.py chemin/du/banc [dossier_sortie]
Requires shapely, matplotlib. KiCad native DRC/fill not performed by this program.
"""
import sys, re, json, csv, uuid, copy, collections, itertools, math
from pathlib import Path
from functools import lru_cache
from shapely.geometry import box, Point, LineString, Polygon
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.collections import PatchCollection
SRC=Path(sys.argv[1]).resolve(); OUT=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else Path(__file__).parent
sys.path.insert(0,str(SRC/'generateurs'))
from validate_kicad import parse,direct,sval
GAP=8.; RAIL=8.; SLOT=2.5; TAB=6.; HOLE=.6; PITCH=1.; OUTSIDE=.15
specs={2:[('panel_universel','FAC_A'),('panel_universel','FAC_B'),('panel_faders','FADERS'),('panel_steps','STEPS'),('panel_cv_reel','CV_JACKS'),('usb_launchpad','USB'),('face_maitre','MAITRE_UI')],4:[('tranche','TR_A'),('tranche','TR_B'),('distribution','DIST'),('backplane','ESP32'),('carte_analogique','VCF'),('cvio','CVIO'),('looper_rp2350','LOOPER'),('sequenceur','SEQ_DRV')]}
def fmt(x):return f'{float(x):.6f}'.rstrip('0').rstrip('.') or '0'
def q(s):return '\0'+s
def dump(s):
 if isinstance(s,list):return '('+' '.join(dump(x) for x in s)+')'
 if s.startswith('\0'):return '"'+s[1:].replace('\\','\\\\').replace('"','\\"')+'"'
 return s
def tag(x,n):return next(z for z in x if isinstance(z,list) and z[0]==n)
def xy(x,n):return tuple(map(float,tag(x,n)[1:3]))
def node(s):return parse(s)
def uid(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'PATCHCORE-RC4-PANEL/'+key))
def shift(z,dx,dy):z[1]=fmt(float(z[1])+dx);z[2]=fmt(float(z[2])+dy)
def walk(x):
 yield x
 for t in x:
  if isinstance(t,list):yield from walk(t)
def line(a,b):
 return node(f'(gr_line (start {fmt(a[0])} {fmt(a[1])}) (end {fmt(b[0])} {fmt(b[1])}) (stroke (width 0.05) (type default)) (layer "Edge.Cuts") (tstamp {uid(str(a)+str(b))}))')
def npth(x,y,d,name):return node(f'(footprint "Panel:NPTH_{fmt(d)}" (layer "F.Cu") (at {fmt(x)} {fmt(y)}) (tstamp {uid(name)}) (attr board_only exclude_from_pos_files exclude_from_bom) (fp_text reference "{name}" (at 0 0) (layer "F.Fab") hide (effects (font (size 1 1) (thickness 0.15)))) (fp_text value "NPTH" (at 0 0) (layer "F.Fab") hide (effects (font (size 1 1) (thickness 0.15)))) (pad "" np_thru_hole circle (at 0 0) (size {fmt(d)} {fmt(d)}) (drill {fmt(d)}) (layers "*.Cu" "*.Mask")))')
def fid(x,y,name):return node(f'(footprint "Panel:Fiducial" (layer "F.Cu") (at {fmt(x)} {fmt(y)}) (tstamp {uid(name)}) (attr smd board_only exclude_from_pos_files exclude_from_bom) (fp_text reference "{name}" (at 0 0) (layer "F.Fab") hide (effects (font (size 1 1) (thickness 0.15)))) (fp_text value "FID" (at 0 0) (layer "F.Fab") hide (effects (font (size 1 1) (thickness 0.15)))) (pad "" smd circle (at 0 0) (size 1 1) (layers "F.Cu" "F.Mask") (solder_mask_margin 0.35)))')
def text(s,x,y,size=1.5):return node(f'(gr_text "{s}" (at {fmt(x)} {fmt(y)}) (layer "F.SilkS") (effects (font (size {size} {size}) (thickness 0.2))) (tstamp {uid(s+str(x)+str(y))}))')
def pack(dim):
 # Slicing floorplans, exact Pareto pruning: no rotation (preserve orientation).
 @lru_cache(None)
 def f(mask):
  if mask & (mask-1)==0:
   i=mask.bit_length()-1;w,h=dim[i];return [(w+GAP,h+GAP,((i,0.,0.),))]
  best={};a=(mask-1)&mask
  while a:
   b=mask^a
   if a<b:
    for wa,ha,pa in f(a):
     for wb,hb,pb in f(b):
      for w,h,pp in [(wa+wb,max(ha,hb),pa+tuple((i,x+wa,y) for i,x,y in pb)),(max(wa,wb),ha+hb,pa+tuple((i,x,y+ha) for i,x,y in pb))]:
       if w+2*RAIL+2*SLOT-GAP<=500 and h+2*RAIL+2*SLOT-GAP<=500:best.setdefault((w,h),pp)
   a=(a-1)&mask
  keep=[];minh=float('inf')
  for (w,h),p in sorted(best.items()):
   if h<minh:keep.append((w,h,p));minh=h
  return keep
 opts=f((1<<len(dim))-1);extra=2*(RAIL+SLOT)-GAP
 # compact, prefer width <=330 or height <=330, as PCBWay assembly limit (bare boards not required)
 w,h,p=min(opts,key=lambda e:((e[0]+extra)*(e[1]+extra),max(e[:2])))
 return w+extra,h+extra,{i:(x+RAIL+SLOT,y+RAIL+SLOT) for i,x,y in p}
def generate(layers,items):
 d=OUT/f'PANEL_{layers}L';d.mkdir(parents=True,exist_ok=True)
 sources=[];dim=[]
 for name,label in items:
  p=SRC/'kicad'/name/(name+'.kicad_pcb');s=parse(p.read_text());ol=tag(s,'gr_rect');assert xy(ol,'start')==(0.,0.)
  dim.append(xy(ol,'end'));sources.append((p,s))
 W,H,pos=pack(dim);print(layers,W,H,pos,flush=True)
 head=[copy.deepcopy(tag(sources[0][1],k)) for k in ('version','generator','general','paper','layers','setup')];tag(head,'paper')[1]=q('A2')
 nets=[];objs=[];holes=[];cuts=[];records=[];refrows=[];tabrows=[];check=[];counts=collections.Counter();shapes=[];allboards=[];refseen=set()
 for i,((name,label),(p,s),(w,h)) in enumerate(zip(items,sources,dim)):
  x,y=pos[i];B=box(x,y,x+w,y+h);allboards.append(B);records.append([label,name,layers,x,y,w,h]);mapping={0:(0,'')}
  for old in direct(s,'net'):
   n=int(old[1]);nn=sval(old[2]);assert n>0;mapping[n]=(len(nets)+1,label+'/'+nn);nets.append(['net',str(len(nets)+1),q(label+'/'+nn)])
  for o in s[1:]:
   if not isinstance(o,list) or o[0] not in ('footprint','segment','via','zone'):continue
   a=copy.deepcopy(o);kind=a[0];counts[kind]+=1
   # footprint geometry local; other items are global
   if kind=='footprint':
    shift(tag(a,'at'),x,y);ref=next(z for z in direct(a,'fp_text') if z[1]=='reference');orig=sval(ref[2]);new=f'P{i+1:02d}_{orig}';assert new not in refseen;refseen.add(new);refrows.append([label,orig,new]);
    # retain local printed designator, make panel ref unique (hidden)
    if 'hide' not in ref:
     printed=copy.deepcopy(ref);printed[1]='user';a.append(printed);ref.insert(next(i for i,v in enumerate(ref) if isinstance(v,list) and v[0]=='effects'),'hide')
    ref[2]=q(new)
    for zz in direct(a,'path'):a.remove(zz)
    fx,fy=xy(a,'at')
    for pad in direct(a,'pad'):
     px,py=xy(pad,'at');pw,ph=xy(pad,'size');shapes.append((label,box(fx+px-pw/2,fy+py-ph/2,fx+px+pw/2,fy+py+ph/2)))
   elif kind=='segment':
    shift(tag(a,'start'),x,y);shift(tag(a,'end'),x,y);shapes.append((label,LineString([xy(a,'start'),xy(a,'end')]).buffer(float(tag(a,'width')[1])/2)))
   elif kind=='via':
    shift(tag(a,'at'),x,y);shapes.append((label,Point(*xy(a,'at')).buffer(float(tag(a,'size')[1])/2)))
   elif kind=='zone':
    for z in walk(a):
     if z[0]=='xy':shift(z,x,y)
    # Check source polygon stays within board; keepout zones are also translated.
    for po in direct(a,'polygon'):
     poly=Polygon([tuple(map(float,z[1:3])) for z in tag(po,'pts')[1:]])
     assert B.buffer(.001).covers(poly),(label,'zone outside')
   for z in walk(a):
    if z[0]=='net':
     nn,nm=mapping[int(z[1])];z[1]=str(nn)
     if len(z)>2:z[2]=q(nm)
    elif z[0]=='net_name':
     n0=int(tag(o,'net')[1]);z[1]=q(mapping[n0][1])
    elif z[0] in ('tstamp','uuid'):z[1]=uid(f'{layers}/{label}/{z[1]}')
   objs.append(a)
  # The remaining panel substrate is a continuous web. Each individual board is surrounded by a routed ring except at tabs.
  tabs=[]
  for side,length in [('top',w),('bottom',w),('left',h),('right',h)]:
   for c in ([length/3,2*length/3] if length>=120 else [length/2]):
    if side=='top': T=box(x+c-TAB/2,y-SLOT-.01,x+c+TAB/2,y+.01);hp=[(x+c+(j-2.5)*PITCH,y-OUTSIDE) for j in range(6)]
    elif side=='bottom':T=box(x+c-TAB/2,y+h-.01,x+c+TAB/2,y+h+SLOT+.01);hp=[(x+c+(j-2.5)*PITCH,y+h+OUTSIDE) for j in range(6)]
    elif side=='left':T=box(x-SLOT-.01,y+c-TAB/2,x+.01,y+c+TAB/2);hp=[(x-OUTSIDE,y+c+(j-2.5)*PITCH) for j in range(6)]
    else:T=box(x+w-.01,y+c-TAB/2,x+w+SLOT+.01,y+c+TAB/2);hp=[(x+w+OUTSIDE,y+c+(j-2.5)*PITCH) for j in range(6)]
    tabs.append(T);tabrows.append([label,side,c,*hp[0],*hp[-1],len(hp),HOLE,PITCH]);
    for j,(hx,hy) in enumerate(hp):holes.append((label,hx,hy,HOLE));objs.append(npth(hx,hy,HOLE,f'MB{layers}_{len(holes)}'))
  ring=box(x-SLOT,y-SLOT,x+w+SLOT,y+h+SLOT).difference(B).difference(unary_union(tabs));cuts.extend(list(ring.geoms) if ring.geom_type=='MultiPolygon' else [ring]);
  # label in waste above each board, between routing gap and next board
  objs.append(text(label,x+w/2,y-SLOT-1.5,1.1))
 # check independent panel geometry
 outer=box(0,0,W,H);material=outer.difference(unary_union(cuts));assert material.geom_type=='Polygon' and material.is_valid
 assert len(material.interiors)==len(cuts)
 for i,B in enumerate(allboards):
  assert outer.covers(B) and not any(B.intersects(C) for C in allboards[:i]);assert material.buffer(.00001).covers(B)
 # each routed slot is a closed contour; no cut overlaps. Copper clearance to slot boundary and drill holes.
 cutgeom=unary_union(cuts);hgeom=unary_union([Point(x,y).buffer(d/2) for _,x,y,d in holes]);minslot=999;minhole=999
 for label,geom in shapes:
  minslot=min(minslot,geom.distance(cutgeom));minhole=min(minhole,geom.distance(hgeom))
 assert minslot>=.3-1e-6 and minhole>=.3-1e-6,(minslot,minhole)
 # Outline and all inner slots closed; no individual board outlines left on Edge.Cuts.
 for r in [material.exterior,*material.interiors]:
  coords=list(r.coords)
  for a,b in zip(coords,coords[1:]):
   if math.dist(a,b)>1e-7:objs.append(line(a,b))
 for j,(x,y) in enumerate([(4,4),(W-4,4),(4,H-4),(W-4,H-4)]):objs.append(npth(x,y,3.2,f'TOOL{layers}_{j+1}'))
 for j,(x,y) in enumerate([(13,4),(W-13,4),(13,H-4)]):objs.append(fid(x,y,f'FID{layers}_{j+1}'))
 objs.append(text(f'PATCHCORE RC4 - {layers}L - CANDIDAT',W/2,4,1.8))
 dest=d/f'PATCHCORE_BANC_{layers}L.kicad_pcb';dest.write_text('(kicad_pcb\n'+'\n'.join(dump(t) for t in head+nets+objs)+'\n)\n',encoding='utf-8')
 parsed=parse(dest.read_text());assert len(direct(parsed,'net'))==len(nets);assert len(set(sval(z[2]) for z in direct(parsed,'net')))==len(nets)
 assert len(direct(parsed,'segment'))==counts['segment'] and len(direct(parsed,'via'))==counts['via'] and len(direct(parsed,'zone'))==counts['zone'];assert len(direct(parsed,'footprint'))==counts['footprint']+len(holes)+7
 for z in walk(parsed):
  if z[0]=='net' and len(z)==3:assert int(z[1])==0 or sval(z[2])==sval(nets[int(z[1])-1][2])
 for fn,header,rows in [('PLACEMENT.csv',['ID','Design source','Couches','X mm','Y mm','Largeur mm','Hauteur mm'],records),('REFERENCES.csv',['ID','Ref carte','Ref panneau'],refrows),('ATTACHES.csv',['ID','Bord','Centre relatif mm','Premier X','Premier Y','Dernier X','Dernier Y','Trous','Diametre mm','Pas mm'],tabrows)]:
  with (d/fn).open('w',encoding='utf-8-sig',newline='') as f:wr=csv.writer(f,delimiter=';');wr.writerow(header);wr.writerows(rows)
 summary={'layers':layers,'width_mm':W,'height_mm':H,'boards':len(items),'unique_designs':len(set(n for n,l in items)),'source_objects':dict(counts),'nets':len(nets),'tabs':len(tabrows),'mousebite_holes':len(holes),'routed_slots':len(cuts),'tooling_holes':4,'fiducials':3,'min_track_pad_to_slot_mm':round(minslot,4),'min_track_pad_to_mousebite_mm':round(minhole,4),'bare_board_area_utilization_pct':round(100*sum(b.area for b in allboards)/(W*H),1),'native_drc':False,'zones_filled':False,'status':'CANDIDAT NON LIBERE'}
 (d/'VERIFICATION.json').write_text(json.dumps(summary,indent=2));print(summary,flush=True)
 # scaled production overview (not Gerber)
 fig,ax=plt.subplots(figsize=(11,9));ax.set_aspect('equal');ax.add_patch(Rectangle((0,0),W,H,facecolor='#e3e5e5',edgecolor='#455a64',lw=1.3));
 for c in cuts:
  xx,yy=c.exterior.xy;ax.fill(xx,yy,'white',edgecolor='#a0a9ae',linewidth=.25)
 for lab,nam,_,x,y,w,h in records:
  ax.add_patch(Rectangle((x,y),w,h,facecolor='#c4dfce' if layers==2 else '#c6d9eb',edgecolor='#354c60',lw=.8));ax.text(x+w/2,y+h/2,f'{lab}\n{int(w)} × {int(h)}',ha='center',va='center',fontsize=8,fontweight='medium')
 for _,x,y,di in holes:ax.plot(x,y,'.',color='#b74b27',markersize=1.6)
 ax.set_xlim(-4,W+4);ax.set_ylim(H+4,-4);ax.set_xlabel('mm');ax.set_ylabel('mm');ax.set_title(f'PATCHCORE RC4 | Panneau {layers} couches | {W:g} × {H:g} mm\n{len(items)} cartes, {summary["unique_designs"]} designs | fraisage + attaches perforées',loc='left',fontsize=13);fig.tight_layout();fig.savefig(d/'APERCU.png',dpi=180);fig.savefig(d/'APERCU.svg');plt.close(fig)
 return summary
if __name__=='__main__':
 OUT.mkdir(parents=True,exist_ok=True)
 results=[generate(k,v) for k,v in specs.items()];(OUT/'SYNTHESE.json').write_text(json.dumps(results,indent=2))
