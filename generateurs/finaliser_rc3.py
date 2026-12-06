#!/usr/bin/env python3
"""Consolide les empreintes candidates, zones de puissance et contrôle des faisceaux."""
from pathlib import Path
import csv,re,uuid,json
R=Path(__file__).resolve().parents[1];K=R/'kicad';lib=K/'PATCHCORE.pretty';lib.mkdir(exist_ok=True)
for p in sorted(K.glob('*/*.kicad_pcb')):
 s=p.read_text();i=0
 def mount(m):
  global i
  i+=1;return f'(fp_text reference "MH{i}"'
 s=re.sub(r'\(fp_text reference "MH"',mount,s)
 if p.stem=='backplane' and '(net_name "+5V")' not in s:
  # Candidate high current plane: requires native fill and cross section review.
  zone=next(l for l in s.splitlines() if '(zone ' in l and '(net_name "GND")' in l)
  net=re.search(r'\(net (\d+) "\+5V"\)',s)[1]
  z=re.sub(r'\(net \d+\)',f'(net {net})',zone,count=1).replace('(net_name "GND")','(net_name "+5V")').replace('"In1.Cu"','"In2.Cu"')
  z=re.sub(r'\(tstamp [\w-]+\)',f'(tstamp {uuid.uuid4()})',z).replace('(thermal_bridge_width 0.35)','(thermal_bridge_width 0.8)')
  s=s.rstrip()[:-1]+z+'\n)\n'
 p.write_text(s)
 # Extract only private candidate footprints. The named official footprints in PCB are NOT qualified.
 for m in re.finditer(r'(?m)^\(footprint "PATCHCORE:([^"\n]+)"[^\n]*\n(?:[^\n]*\n)*?^\)',s):
  name=m[1];lines=m[0].splitlines();header=f'(footprint "{name}" (version 20240108) (generator patchcore) (layer "F.Cu")'
  body=[]
  for l in lines[1:-1]:
   l=re.sub(r'\(net \d+ "[^"\n]*"\)','',l)
   l=re.sub(r'\(fp_text reference "[^"]*"','(fp_text reference "REF**"',l)
   l=re.sub(r'\(fp_text value "[^"]*"',f'(fp_text value "{name}"',l)
   body.append(l)
  attr='through_hole' if any('thru_hole' in l for l in body) else 'smd'
  (lib/(name+'.kicad_mod')).write_text(header+'\n(attr '+attr+')\n'+'\n'.join(body)+'\n)\n')
 (p.parent/'fp-lib-table').write_text('(fp_lib_table\n (version 7)\n (lib (name "PATCHCORE")(type "KiCad")(uri "${KIPRJMOD}/../PATCHCORE.pretty")(options "")(descr "Empreintes candidates RC3 - a qualifier"))\n)\n')
(lib/'NPTH_M3_CANDIDATE.kicad_mod').write_text('(footprint "NPTH_M3_CANDIDATE" (version 20240108) (generator patchcore) (layer "F.Cu") (attr exclude_from_pos_files exclude_from_bom) (fp_text reference "REF**" (at 0 -2) (layer "F.SilkS") hide (effects (font (size .8 .8) (thickness .12)))) (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask")))\n')
maps={p.parent.name:{(x['Reference'],x['Pin']):x['Net'] for x in csv.DictReader(p.open(encoding='utf-8-sig'),delimiter=';')} for p in K.glob('*/*_nets.csv')}; errors=[];n=nc=0
for x in csv.DictReader((R/'docs/CABLAGE_FACADES_RC3.csv').open(encoding='utf-8-sig'),delimiter=';'):
 a,ref,pin,net,remote,rpin=x.values();dest,rr=remote.split();b={'MATRIX':'facade_patch','CVIO':'cvio','SEQUENCEUR':'sequenceur'}.get(dest,'tranche'); na=maps[a].get((ref,pin));nb=maps[b].get((rr,rpin));n+=1;nc+=not net
 if na!=net or (net and nb!=net):errors.append((a,ref,pin,net,na,b,rr,rpin,nb))
report={'broches':n,'utilisees':n-nc,'non_connectees_facade':nc,'erreurs':errors};(R/'rapports/cablage_facades_rc3.json').write_text(json.dumps(report,indent=2));print(report);assert not errors
