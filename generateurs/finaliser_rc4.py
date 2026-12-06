#!/usr/bin/env python3
"""RC4: consolidate active hardware, derive harnesses, verify exact physical chain.
No native DRC, no fabrication release. Run after generation/routing.
"""
from pathlib import Path
import sys,csv,json,collections,re
import machine as M
from validate_kicad import parse,direct,sval
R=Path(__file__).resolve().parents[1]; K=R/'kicad'; D=R/'docs'; B=R/'bom'
Q={'tranche':16,'panel_universel':16,'distribution':4,'panel_faders':3,'panel_steps':2,'panel_cv_reel':1,'backplane':1,'carte_analogique':1,'cvio':1,'looper_rp2350':1,'usb_launchpad':1,'face_maitre':1,'sequenceur':1}
def csvread(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter=';'))
def write(p,header,rows):
 with p.open('w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f,delimiter=';');w.writerow(header);w.writerows(rows)
ns={b:{(r['Reference'],int(r['Pin'])):r['Net'] for r in csvread(K/b/f'{b}_nets.csv')} for b in Q};parts={b:csvread(K/b/f'{b}_components.csv') for b in Q}
# physical instances, not board models. Connect only known signal pin pairs.
models={'MASTER':'backplane','CVIO':'cvio','MAX':'sequenceur','LOOPER':'looper_rp2350','CVP':'panel_cv_reel'}
for i in range(16):models[f'TR{i}']='tranche';models[f'P{i}']='panel_universel'
for i in range(4):models[f'DIST{i}']='distribution'
for i in range(3):models[f'FADER{i}']='panel_faders'
for i in range(2):models[f'STEP{i}']='panel_steps'
rows=[];parents={}
def find(x):
 parents.setdefault(x,x)
 if parents[x]!=x:parents[x]=find(parents[x])
 return parents[x]
def node(i,r,p):
 n=ns[models[i]][r,p];return (i,n) if n not in ('','-','RESERVE') else None
def join(a,b):
 if a and b:parents[find(a)]=find(b)
def wire(a,ra,pa,b,rb,pb,kind='nappe',note=''):
 na,nb=node(a,ra,pa),node(b,rb,pb);assert not ((na is None) != (nb is None)) or kind=='nappe facade' or kind=='IDC34', (a,ra,pa,b,rb,pb,na,nb)
 rows.append([kind,a,ra,pa,ns[models[a]][ra,pa],b,rb,pb,ns[models[b]][rb,pb],note]);join(na,nb)
# exact master/group and group/tranche cables
for i in range(4):
 for p in range(1,41):wire('MASTER',f'J{40+i}',p,f'DIST{i}','J1',p,'IDC40','detrompe, 1:1')
 for j in range(4):
  for p in range(1,35):wire(f'DIST{i}',f'J{2+j}',p,f'TR{i*4+j}','J1',p,'IDC34','detrompe, 1:1')
# patch serial chain in a separate cable: bus controls/rail from IDC34.
for a,b in [(6,1),(2,2),(8,3),(10,4),(9,5),(2,6)]:wire('MASTER','J31',a,'TR0','J6',b,'adaptateur patch','J31 autres broches non cablees sauf OC')
for i in range(15):
 for p in range(1,7):wire(f'TR{i}','J7',p,f'TR{i+1}','J6',p,'patch 6','direction J7 vers J6; dernier J7 libre')
for a,b in [(12,1),(10,2)]:wire('MASTER','J31',a,'TR15','J9',b,'USB OC','seulement TR15, J9 autres tranches libre')
# Universal panel: some pins on the active tranche deliberately have no connection on the panel.
for i in range(16):
 for a,b,n in [('J1','J3',20),('J2','J4',10),('J3','J8',10),('J4','J5',10)]:
  for p in range(1,n+1):wire(f'P{i}',a,p,f'TR{i}',b,p,'nappe facade','1:1; organes non utilises non montes')
# CV I/O analog direct channels: keep separate from logical jacks.
for p in range(1,7):wire('CVIO','J4',p,'TR14','J2',p,'CV ADC','1:1, analogique')
for i in range(8):
 j=6+2*i if i<4 else 7+2*(i-4)
 for p in range(1,4):wire('CVP',f'J{i+1}',p,'CVIO',f'J{j}',p,'CV physique','vert, jamais patch logique')
# fader extension terminals -> panel terminals, not another potentiometer in parallel.
for k,tr,offset in [(0,3,0),(1,3,4),(2,13,0)]:
 for i in range(4):
  for p in range(1,4):wire(f'FADER{k}',f'J{i+1}',p,f'P{tr}',f'RV{offset+i+1}',p,'extension faders','ne pas monter de potentiometre sur RV de la facade')
for k,tr in [(0,7),(1,8)]:
 for i in range(8):
  for p in range(1,4):wire(f'STEP{k}',f'J{i+1}',p,f'P{tr}',f'RV{i+1}',p,'extension SEQ','ne pas monter de potentiometre en parallele')
  for p in range(1,3):wire(f'STEP{k}',f'J{10+i}',p,f'P{tr}',f'SW{i+1}',p,'extension SEQ','ne pas monter de poussoir en parallele')
 for p in range(1,11):wire(f'STEP{k}','J20',p,'MAX',f'J{2+k}',p,'MAX7219','DIG4 ou DIG5, jamais LED de tranche')
# Validate the old point-to-point bus equivalence, including every individual /CS.
old={ (r['Reference'],int(r['Pin'])):r['Net'] for r in csvread(R/'archive_rc3/backplane/backplane_nets.csv')}
def same(a,b):return a and b and find(a)==find(b)
checks=0
oldgroups={}; newgroups={}
for i in range(16):
 for p in range(1,35):
  n=old[f'J{15+i}',p]
  if p in (1,3,18,24):continue
  x=find(node(f'TR{i}','J1',p));assert oldgroups.setdefault(n,x)==x,(i,p,n);assert newgroups.setdefault(x,n)==n,(i,p,n);
  if n in ns['backplane'].values():assert same(('MASTER',n),node(f'TR{i}','J1',p)),(i,p,n)
  checks+=1
# Every individual master signal must remain distinct (except explicitly named same net).
masters={}
for i,n in list(parents):
 if i=='MASTER':
  x=find((i,n));assert x not in masters or masters[x]==n,(masters[x],n);masters[x]=n
# Physical register order and mapping: 595 MOSI near-to-far, 165 MISO near-to-far.
outputs=[('MASTER','U2'),('MASTER','U3'),('MASTER','U4')]+[(f'TR{i}','U4') for i in range(16)]+[(f'TR{i}','U5') for i in range(16)]
inputs=[('MASTER','U5')]+[(f'TR{i}','U3') for i in range(16)]+[(f'TR{i}','U6') for i in range(16)]
assert same(('MASTER','SHIFT_MOSI'),node(*outputs[0],14));assert same(('MASTER','SHIFT_MISO'),node(*inputs[0],9))
for a,b in zip(outputs,outputs[1:]):assert same(node(*a,9),node(*b,14)),(a,b)
for a,b in zip(inputs,inputs[1:]):assert same(node(*a,10),node(*b,9)),(a,b)
assert same(('MASTER','USB_OC_N'),node('TR15','U6',3));assert all(not same(('MASTER','USB_OC_N'),node(f'TR{i}','U6',3)) for i in range(15))
# source/dest bit mapping exact against symbol pin assignment and front panel jacks.
maprows=csvread(D/'PATCH_MAPPING_RC4.csv');src={int(x['ID logique base 0']):(int(x['Octet local']),int(x['Bit'])) for x in maprows if x['Type']=='Source'};dst={int(x['ID logique base 0']):(int(x['Octet local']),int(x['Bit'])) for x in maprows if x['Type']=='Destination'}
header=(R/'firmware/main/patch_layout_rc4.h').read_text();
for name,mp in [('source_bits',src),('dest_bits',dst)]:
 values=list(map(int,re.search(name+r' = \{([^}]+)\}',header)[1].split(',')));assert values==[8*mp[i][0]+mp[i][1] for i in range(len(mp))],name
assert len(src)==36 and len(dst)==57 and len(set(src.values()))==36 and len(set(dst.values()))==57
j=0
for i,t in enumerate(M.TRANCHES):
 for b,v in enumerate(t['outs']):assert src[v-1]==(i,b) and ns['tranche']['U5',[15,1,2,3][b]]==f'PATCH_GATE{b}' and same(node(f'TR{i}','J8',5+b),node(f'P{i}',f'JO{b+1}',1));checks+=1
 for b,_ in enumerate(t['ins']):assert dst[j]==(i,b) and ns['tranche']['U6',11+b]==f'DST{b}_LOGIC' and same(node(f'TR{i}','J8',1+b),node(f'P{i}',f'JI{b+1}',1));j+=1;checks+=1
# Simulate bit positions through both serial chains, including dummy DMA byte and USB OC.
for s,(i,b) in src.items():
 p=[0]*16;p[i]=1<<b; tx=[0]+p[::-1]+[0]*16+[0x60,255,255];assert len(tx)==36
 phys=tx[-35:][::-1];assert phys[19+i]==1<<b and sum(phys[19:])==1<<b
for d,(i,b) in dst.items():
 rx=[255]*36;rx[17+i]&=~(1<<b);found=[k for k,(ti,tb) in dst.items() if not (rx[17+ti]&(1<<tb))];assert found==[d]
rx=[255]*36;rx[17+15]&=~(1<<4);assert not(rx[32]&(1<<4)) and all(rx[17+i]&(1<<b) for i,b in dst.values())
write(D/'CABLAGE_RC4.csv',['Type','Instance A','Connecteur A','Broche A','Net A','Instance B','Connecteur B','Broche B','Net B','Consigne'],rows)
# Exact placement coordinates for panel mechanical adaptation (no cutting/drilling approval).
placements=[]
for b in Q:
 if not b.startswith('panel_'):continue
 pcb=parse((K/b/f'{b}.kicad_pcb').read_text())
 for fp in direct(pcb,'footprint'):
  ref=next(sval(r[2]) for r in direct(fp,'fp_text') if r[1]=='reference');xy=direct(fp,'at')[0];kind='axe jack candidat' if 'PJ301' in sval(fp[1]) else 'axe LED candidat' if 'LED3' in sval(fp[1]) else 'pastilles/connection, PAS axe organe'
  placements.append([b,ref,xy[1],xy[2],kind,sval(fp[1])])
write(D/'PLACEMENTS_FACADES_RC4.csv',['Carte','Reference','X mm','Y mm','Nature','Empreinte candidate'],placements)
# BOM: distinguish pads/terminal placeholders, actual organ population, raw PCB quantities.
inv=[];detail=[];groups=collections.defaultdict(list); totals=collections.Counter();pop={k:0 for k in ('pot','fader','step','switch','led','jack')}
for b,mult in Q.items():
 p=K/b/f'{b}.kicad_pcb';pcb=parse(p.read_text());sch=parse((K/b/f'{b}.kicad_sch').read_text());rootid=direct(sch,'uuid')[0][1];schids={next(sval(a[2]) for a in direct(x,'property') if sval(a[1])=='Reference'):direct(x,'uuid')[0][1] for x in direct(sch,'symbol')};
 for fp in direct(pcb,'footprint'):
  ref=next(sval(x[2]) for x in direct(fp,'fp_text') if x[1]=='reference');
  if ref in schids:assert sval(direct(fp,'path')[0][1])==f'/{rootid}/{schids[ref]}',(b,ref)
 w,h=map(float,direct(direct(pcb,'gr_rect')[0],'end')[0][1:3]);l=len([a for a in direct(pcb,'layers')[0][1:] if sval(a[1]).endswith('.Cu')]);report=json.loads((K/b/'verification_pcb_export.json').read_text());errors=sum(len(report[k]) for k in ['netlist_mismatches','disconnected_nets','clearance_violations','edge_violations']);inv.append([b,w,h,l,mult,20 if mult==16 else 5,report['pads'],report['nets'],errors,'NON LIBERE'])
 for x in parts[b]:
  ref,typ,val,fp=(x[k] for k in ('Reference','Symbol','Value','Footprint'));qty=mult;status='Empreinte candidate à qualifier'
  if b=='panel_universel':
   if ref.startswith('JI'):qty=sum(len(t['ins'])>=int(ref[2:]) for t in M.TRANCHES)
   elif ref.startswith('JO'):qty=sum(len(t['outs'])>=int(ref[2:]) for t in M.TRANCHES)
   elif ref.startswith('DOUT'):qty=sum(len(t['outs'])>=int(ref[4:]) for t in M.TRANCHES)
   elif ref.startswith(('RV','SW')):qty=0;status='Pastilles de connexion, pas de composant PCB; voir organes hors carte'
  if 'PATCHCORE_Terminal' in fp:qty=0;status='Pastilles / câble ou connecteur à choisir; pas un MPN'
  detail.append([b,ref,typ,val,fp,mult,qty,status]);groups[b,typ,val,fp,mult,status].append((ref,qty));totals[typ]+=qty
write(B/'BOM_RC4_par_reference.csv',['Carte','Repère','Symbole','Valeur','Empreinte indicative','Nb cartes','Qté montage machine','Statut'],detail)
write(B/'BOM_RC4_par_carte.csv',['Carte','Symbole','Valeur','Empreinte indicative','Qté positions par PCB','Nb PCB','Qté montage machine','Repères','Statut'],[[b,t,v,f,len(items),m,sum(q for _,q in items),','.join(r for r,_ in items),s] for (b,t,v,f,m,s),items in sorted(groups.items())])
write(D/'INVENTAIRE_PCB_RC4.csv',['PCB','Largeur mm','Hauteur mm','Couches','Quantité machine','Lot indicatif','Pastilles','Réseaux','Erreurs contrôle Python','Statut'],inv)
# copy previously established physical extras, update hardware-specific connectors, do not treat as additive to schematic BOM.
extra=csvread(B/'BOM_RC3_complements_physiques.csv');extra=[list(x.values()) for x in extra if x['Sous-ensemble']!='Châssis'];extra.extend([['Châssis','IDC 40 points détrompé','4 nappes','MASTER vers DIST','connecteurs PCB déjà dans BOM'],['Châssis','IDC 34 points détrompé','16 nappes','DIST vers TR','connecteurs PCB déjà dans BOM'],['Châssis','Faisceau patch 6 points','15 + adaptateur maître','J7 -> J6, câblage directionnel','plus retour USB OC 2 fils'],['Châssis','Nappes façade 20 / 10 points','16 jeux','J1/J2/J3/J4 vers tranche','connecteurs et sens à qualifier'],['Façades','Fils courts organes et extensions','à mesurer','pot/fader/switch non implantés mécaniquement','ne pas monter en double'],['Châssis','Faisceaux autres connecteurs / fixation / boutons','à définir','voir CABLAGE_RC4.csv et références réelles','aucune quantité achat finale']]);write(B/'BOM_RC4_complements_physiques.csv',list(csvread(B/'BOM_RC3_complements_physiques.csv')[0].keys()),extra)
assert sum(r[4] for r in inv)==49
assert sum(x[6] for x in detail if x[0]=='panel_universel' and x[1].startswith(('JI','JO')))==93
assert sum(x[6] for x in detail if x[0]=='panel_universel' and x[1].startswith('DOUT'))==36
stats={'models':len(Q),'physical_boards':sum(Q.values()),'pads':sum(x[6] for x in inv),'nets':sum(x[7] for x in inv),'errors_geometry':sum(x[8] for x in inv),'harness_pins':len(rows),'equivalence_checks':checks,'chain_out_bytes':len(outputs),'chain_in_bytes':len(inputs),'dma_bytes':36,'native_drc':False}
(R/'rapports/rc4/bilan.json').write_text(json.dumps(stats,indent=2));print(json.dumps(stats,indent=2))
