#!/usr/bin/env python3
"""Independent comparison of original vs panel: copper objects and local pad geometry, net isolation, outline loops."""
import sys,csv,collections,json
from pathlib import Path
from shapely.geometry import LineString
from shapely.ops import polygonize
src=Path(sys.argv[1]);out=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).parent
sys.path.insert(0,str(src/'generateurs'))
from validate_kicad import parse,direct,sval
def tag(x,n):return direct(x,n)[0]
def xy(x,n):return tuple(float(v) for v in tag(x,n)[1:3])
def walk(x):
 yield x
 for z in x:
  if isinstance(z,list):yield from walk(z)
def norm(z,ignore=()):
 if isinstance(z,list):return tuple(norm(x,ignore) for x in z if not(isinstance(x,list) and x[0] in ignore))
 return z

def shifted(p,dx,dy):return (round(p[0]-dx,6),round(p[1]-dy,6))
def nets(b):return {int(t[1]):sval(t[2]) for t in direct(b,'net')}|{0:''}
def ref(fp):return sval(next(t[2] for t in direct(fp,'fp_text') if t[1]=='reference'))
def copper(obj,nd,dx,dy,prefix=''):
 kind=obj[0]
 n=nd[int(tag(obj,'net')[1])] if direct(obj,'net') else ''
 if n and prefix:assert n.startswith(prefix+'/');n=n[len(prefix)+1:]
 if kind=='segment':return(kind,n,sval(tag(obj,'layer')[1]),float(tag(obj,'width')[1]),shifted(xy(obj,'start'),dx,dy),shifted(xy(obj,'end'),dx,dy))
 if kind=='via':return(kind,n,shifted(xy(obj,'at'),dx,dy),norm(tag(obj,'size')),norm(tag(obj,'drill')),norm(tag(obj,'layers')))
 if kind=='zone':
  # compare every vertex and zone settings, apart from net, ID and coordinate data
  polys=tuple(tuple(shifted(tuple(map(float,v[1:3])),dx,dy) for v in tag(p,'pts')[1:]) for p in direct(obj,'polygon'))
  return(kind,n,polys,norm(obj,('net','net_name','tstamp','uuid','polygon')))
 raise ValueError(kind)
for L in (2,4):
 d=out/f'PANEL_{L}L';b=parse((d/f'PATCHCORE_BANC_{L}L.kicad_pcb').read_text());nd=nets(b);maps=list(csv.DictReader((d/'PLACEMENT.csv').open(encoding='utf-8-sig'),delimiter=';'));refs=list(csv.DictReader((d/'REFERENCES.csv').open(encoding='utf-8-sig'),delimiter=';'));fp={ref(x):x for x in direct(b,'footprint')};assert len(fp)==len(direct(b,'footprint'));c=collections.Counter();used=collections.Counter()
 for r in maps:
  label=r['ID'];name=r['Design source'];x,y=float(r['X mm']),float(r['Y mm']);s=parse((src/'kicad'/name/(name+'.kicad_pcb')).read_text());sn=nets(s);assert norm(tag(s,'layers'))==norm(tag(b,'layers'))
  # footprint geometry (including holes, pads, silk/fab local drawings) remains the same.
  rm={v['Ref carte']:v['Ref panneau'] for v in refs if v['ID']==label}
  for orig in direct(s,'footprint'):
   new=fp[rm[ref(orig)]];assert orig[1]==new[1];assert shifted(xy(new,'at'),x,y)==shifted(xy(orig,'at'),0,0)
   op=direct(orig,'pad');np=direct(new,'pad');assert len(op)==len(np)
   for a,z in zip(op,np):
    assert norm(a,('net','tstamp','uuid'))==norm(z,('net','tstamp','uuid'))
    old=sn[int(tag(a,'net')[1])] if direct(a,'net') else '';nn=nd[int(tag(z,'net')[1])] if direct(z,'net') else '';assert nn==(label+'/'+old if old else '')
   assert norm(orig,('at','path','fp_text','pad','tstamp','uuid'))==norm(new,('at','path','fp_text','pad','tstamp','uuid'))
   c['footprints']+=1;c['pads']+=len(op)
  for kind in ('segment','via','zone'):
   expected=collections.Counter(copper(o,sn,0,0) for o in direct(s,kind))
   # Some keepouts have net zero, so select via geometric containment of their first coordinate instead of net name.
   actual=[]
   for o in direct(b,kind):
    nn=nd[int(tag(o,'net')[1])] if direct(o,'net') else ''
    if nn.startswith(label+'/'):actual.append(o)
    elif not nn:
     p=xy(o,'start') if kind=='segment' else xy(o,'at') if kind=='via' else tuple(map(float,tag(tag(o,'polygon'),'pts')[1][1:3]))
     if x-1e-6<=p[0]<=x+float(r['Largeur mm'])+1e-6 and y-1e-6<=p[1]<=y+float(r['Hauteur mm'])+1e-6:actual.append(o)
   assert expected==collections.Counter(copper(o,nd,x,y,label) for o in actual),(L,label,kind)
   c[kind]+=len(actual)
 lines=[LineString([xy(z,'start'),xy(z,'end')]) for z in direct(b,'gr_line') if sval(tag(z,'layer')[1])=='Edge.Cuts'];loops=list(polygonize(lines));assert abs(sum(l.length for l in lines)-sum(p.exterior.length for p in loops))<1e-5
 assert all('/' in n for i,n in nd.items() if i)
 print(f'{L}L PASS: {len(maps)} boards; {dict(c)}; {len(loops)} closed edge loops; all source copper, pad geometry and zones preserved; isolated net namespaces.')
