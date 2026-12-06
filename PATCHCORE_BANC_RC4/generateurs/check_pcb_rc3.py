#!/usr/bin/env python3
"""Read exported PCB independently. Check pad/net mapping, physical continuity and clearance.
Zones intentionally NOT counted; their actual fill needs native KiCad."""
import sys,csv,json,math
from pathlib import Path
from collections import defaultdict
from shapely.geometry import box,Point,LineString
from shapely.strtree import STRtree
from validate_kicad import parse,direct,sval
ROOT=Path(__file__).resolve().parents[1]
def tag(node,name):return direct(node,name)[0]
def coord(node,name):return tuple(float(v) for v in tag(node,name)[1:3])
def check(p):
 board=p.stem;s=parse(p.read_text()); layerlist=[sval(a[1]) for a in tag(s,'layers')[1:] if sval(a[1]).endswith('.Cu')];names={int(n[1]):sval(n[2]) for n in direct(s,'net')}; data=[]; padmap={}; refs={};bad=[]
 expected={(r['Reference'],r['Pin']):r['Net'] if r['Net'] not in ('','-') else '' for r in csv.DictReader(p.with_name(board+'_nets.csv').open(encoding='utf-8-sig'),delimiter=';')}
 def put(n,g,ll,label,pad=False):
  idx=len(data);data.append((n,g,ll,label,pad));return idx
 for fp in direct(s,'footprint'):
  ref=next((sval(r[2]) for r in direct(fp,'fp_text') if r[1]=='reference'),'MOUNT');x,y=coord(fp,'at');
  if any(sval(z[1])!='' for z in direct(fp,'pad')):refs[ref]=sval(fp[1])
  for pad in direct(fp,'pad'):
   pin=sval(pad[1]);dx,dy=coord(pad,'at');w,h=coord(pad,'size');
   if pad[2]=='np_thru_hole':
    put(0,Point(x+dx,y+dy).buffer(max(w,h)/2),layerlist,ref+'.NPTH',False);continue
   num=int(tag(pad,'net')[1]) if direct(pad,'net') else 0;net=names.get(num,'');key=(ref,pin);padmap[key]=net
   if key not in expected or expected[key]!=net:bad.append([ref,pin,net,expected.get(key)])
   ll=layerlist if pad[2]=='thru_hole' else ['F.Cu'];put(num,box(x+dx-w/2,y+dy-h/2,x+dx+w/2,y+dy+h/2),ll,f'{ref}.{pin}',True)
 for tr in direct(s,'segment'):
  a=coord(tr,'start');b=coord(tr,'end');n=int(tag(tr,'net')[1]);w=float(tag(tr,'width')[1]);put(n,LineString([a,b]).buffer(w/2),[sval(tag(tr,'layer')[1])],'track')
 for via in direct(s,'via'):
  n=int(tag(via,'net')[1]);size=float(tag(via,'size')[1]);put(n,Point(*coord(via,'at')).buffer(size/2),layerlist,'via')
 bad.extend([a,b,'missing',expected[a,b]] for a,b in expected.keys()-padmap.keys());parents=list(range(len(data)))
 def find(a):
  while parents[a]!=a:parents[a]=parents[parents[a]];a=parents[a]
  return a
 def union(a,b):
  a,b=find(a),find(b)
  if a!=b:parents[a]=b
 clearance=[];nearest=99.;edge=[];outline=direct(s,'gr_rect')[0];w,h=coord(outline,'end');bounds=box(.5,.5,w-.5,h-.5)
 for n,g,ll,lab,_ in data:
  if not bounds.covers(g):edge.append(lab)
 for l in layerlist:
  ids=[i for i,(_,_,ll,_,_) in enumerate(data) if l in ll];gs=[data[i][1] for i in ids];idx=STRtree(gs)
  for k,g in enumerate(gs):
   i=ids[k];n=data[i][0]
   for jj in idx.query(g.buffer(.251)):
    j=ids[int(jj)]
    if j<=i:continue
    n2=data[j][0];dist=g.distance(data[j][1]);same=n==n2 and n!=0
    if same:
     if dist<.00001:union(i,j)
    else:
     nearest=min(nearest,dist)
     if dist<.2-1e-6:clearance.append([l,data[i][3],names.get(n,'NC'),data[j][3],names.get(n2,'NC'),round(dist,5)])
 connected=defaultdict(set);isolated=[]
 for i,(n,g,ll,lab,is_pad) in enumerate(data):
  if is_pad and n:connected[n].add(find(i))
 for n,groups in connected.items():
  if len(groups)>1:
   isolated.append([names[n],[[data[i][3] for i,(nn,_,_,_,isp) in enumerate(data) if nn==n and isp and find(i)==root] for root in sorted(groups)]])
 out={'board':board,'components':len(refs),'pads':len(padmap),'nets':len(names),'layers':layerlist,'netlist_mismatches':bad,'disconnected_nets':isolated,'clearance_violations':clearance,'edge_violations':edge,'min_observed_clearance_mm':round(nearest,4) if nearest<99 else '>=0.25','zone_filled_and_checked':False,'native_drc':False}
 (p.parent/'verification_pcb_export.json').write_text(json.dumps(out,indent=2));print(json.dumps({**out,'netlist_mismatches':len(bad),'disconnected_nets':len(isolated),'clearance_violations':len(clearance),'edge_violations':len(edge)}));return not(bad or isolated or clearance or edge)
if __name__=='__main__':
 paths=[ROOT/'kicad'/x/(x+'.kicad_pcb') for x in sys.argv[1:]] if len(sys.argv)>1 else sorted((ROOT/'kicad').glob('*/*.kicad_pcb'))
 ok=[check(p) for p in paths];sys.exit(0 if ok and all(ok) else 1)
