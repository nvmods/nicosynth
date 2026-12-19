from pathlib import Path
import csv
from collections import defaultdict, Counter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor, white
ROOT=Path(__file__).parent
P='BIONIC_LM13700_R01'
parts={}; nets={}
def part(ref,value,kind,fp,pins):
    assert ref not in parts
    parts[ref]=(value,kind,fp)
    for pin,net in pins.items():
        assert (ref,str(pin)) not in nets
        nets[ref,str(pin)]=net
def res(ref,v,a,b):
    part(ref,v,'Résistance 1 %','Axial 1/4 W',{1:a,2:b})
def cap(ref,v,a,b,kind='Condensateur non polarisé',fp='Radial'):
    part(ref,v,kind,fp,{1:a,2:b})
def jack(ref,name,n):
    part(ref,name,'Jack mono 3,5 mm','TS',{ 'TIP':n,'SLEEVE':'GND'})
u1={6:'-V',11:'+V',7:'GND',10:'GND',2:'NC',15:'NC',8:'NC',9:'NC'}
u2={4:'+V',11:'-V'}
for ch in (1,2):
    s=str(ch); r=lambda i:f'R{(ch-1)*9+i}'; cc=lambda i:f'C{(ch-1)*2+i}'
    rv=lambda i:f'RV{(ch-1)*2+i}'; j=lambda i:f'J{(ch-1)*3+i}'
    n=lambda b:b+s
    jack(j(1),'AUDIO IN',n('IN')); jack(j(2),'CV IN',n('CV')); jack(j(3),'AUDIO OUT',n('OUT'))
    part(rv(1),'100k B','Potentiomètre linéaire','THT',{1:'GND',2:n('W'),3:n('CV')})
    res(r(1),'47k',n('W'),n('SUM'))
    res(r(2),'1k',n('CTRL'),n('BASE'))
    res(r(3),'15k',n('COL'),n('IABC'))
    res(r(4),'220k','+V',n('TRIMTOP'))
    part(rv(2),'1k','Trimmer linéaire','THT',{1:'GND',2:n('REF'),3:n('TRIMTOP')})
    part(f'Q{ch}','2N3906','Transistor PNP','TO-92',{ 'E':n('SUM'),'B':n('BASE'),'C':n('COL')})
    part(f'D{ch}','1N4148','Diode signal','DO-35',{'A':n('BASE'),'K':n('SUM')})
    cap(cc(1),'1nF',n('CTRL'),n('SUM'))
    res(r(5),'100k',n('IN'),n('ATT'))
    res(r(6),'220R',n('ATT'),'GND')
    res(r(7),'220R',n('POS'),'GND')
    res(r(8),'220k',n('IOUT'),n('BUF'))
    cap(cc(2),'22pF',n('IOUT'),n('BUF'),'Condensateur C0G','Radial')
    res(r(9),'1k',n('BUF'),n('OUT'))
    p=(1,3,4,5) if ch==1 else (16,14,13,12)
    u1.update(dict(zip(p,[n('IABC'),n('POS'),n('ATT'),n('IOUT')])))
    p=(1,2,3,7,6,5) if ch==1 else (8,9,10,14,13,12)
    u2.update(dict(zip(p,[n('CTRL'),n('SUM'),n('REF'),n('BUF'),n('IOUT'),'GND'])))
part('U1','LM13700N','Double OTA','DIP-16',u1)
part('U2','TL074CN','Quadruple AOP','DIP-14',u2)
part('J7','IDC 2x5','Alimentation Eurorack','Détrompé',{i:('-12BUS' if i<=2 else 'GND' if i<=8 else '+12BUS') for i in range(1,11)})
part('D3','1N5819','Schottky','DO-41',{'A':'+12BUS','K':'+V'})
part('D4','1N5819','Schottky','DO-41',{'A':'-V','K':'-12BUS'})
cap('C5','10uF / 25V','+V','GND','Électrolytique polarisé','Radial')
cap('C6','10uF / 25V','GND','-V','Électrolytique polarisé','Radial')
for i in range(7,11): cap('C'+str(i),'100nF / 50V','+V' if i%2 else '-V','GND')
groups=defaultdict(list)
for ref,(v,k,f) in parts.items(): groups[(k,v,f)].append(ref)
extras=[('Support DIP','DIP-16','THT',1,''),('Support DIP','DIP-14','THT',1,''),('Plaque à pastilles','Protoboard','2,54 mm',1,''),('Fil rigide isolé','Assortiment','',1,'')]
with open(ROOT/(P+'_BOM.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f,delimiter=';'); w.writerow(['Type','Valeur','Format','Quantité','Références','En stock ?'])
    for (k,v,fp),refs in groups.items():w.writerow([k,v,fp,len(refs),' '.join(refs),''])
    for e in extras:w.writerow([*e,''])
with open(ROOT/(P+'_connexions.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f,delimiter=';'); w.writerow(['Composant','Broche','Net'])
    for (ref,pin),net in nets.items():w.writerow([ref,pin,net])
assert len(u1)==16 and len(u2)==14
counts=Counter(nets.values())
assert all(v>=2 for k,v in counts.items() if k!='NC'),counts
assert len(parts)==47, len(parts)
W,H=landscape(A4); c=canvas.Canvas(str(ROOT/(P+'_Schema.pdf')),pagesize=(W,H))
ink=HexColor('#16293c'); blue=HexColor('#146e90'); teal=HexColor('#197b62'); gray=HexColor('#64748b'); light=HexColor('#edf4f7')
def tx(x,y,t,z=9,b=False,col=ink):
    c.setFillColor(col);c.setFont('Helvetica-Bold' if b else 'Helvetica',z);c.drawString(x,y,t)
def center(x,y,t,z=9,b=False,col=ink):
    c.setFillColor(col);c.setFont('Helvetica-Bold' if b else 'Helvetica',z);c.drawCentredString(x,y,t)
def wire(*pts):
    c.setStrokeColor(ink);c.setLineWidth(1.05); p=c.beginPath();p.moveTo(*pts[0])
    for xy in pts[1:]:p.lineTo(*xy)
    c.drawPath(p)
def dot(x,y):
    c.setFillColor(ink);c.circle(x,y,2,stroke=0,fill=1)
def gnd(x,y):
    wire((x,y),(x,y-6));wire((x-7,y-6),(x+7,y-6));wire((x-4,y-9),(x+4,y-9));wire((x-2,y-12),(x+2,y-12))
def label(x,y,t):
    tx(x,y,t,8,True,teal)
def rect(x,y,w,h,fill=white):
    c.setStrokeColor(ink);c.setFillColor(fill);c.setLineWidth(1);c.rect(x,y,w,h,stroke=1,fill=1)
def rh(x1,x2,y,t):
    mid=(x1+x2)/2; b=16
    wire((x1,y),(mid-b,y));rect(mid-b,y-4,b*2,8);wire((mid+b,y),(x2,y))
    center(mid,y+9,t,8,True)
def rv(x,y1,y2,t,side=1):
    m=(y1+y2)/2; b=13
    wire((x,y1),(x,m+b));rect(x-4,m-b,8,2*b);wire((x,m-b),(x,y2))
    tx(x+8 if side==1 else x-68,m-3,t,8,True)
def ch(x1,x2,y,t):
    m=(x1+x2)/2;wire((x1,y),(m-3,y));wire((m-3,y-9),(m-3,y+9));wire((m+3,y-9),(m+3,y+9));wire((m+3,y),(x2,y));center(m,y+13,t,8,True)
def diode(x1,x2,y,t,reverse=False):
    m=(x1+x2)/2;d=-1 if reverse else 1
    wire((x1,y),(m-9,y));wire((m+9,y),(x2,y))
    wire((m-7*d,y-7),(m+7*d,y),(m-7*d,y+7),(m-7*d,y-7))
    wire((m+7*d,y-8),(m+7*d,y+8))
    center(m,y+12,t,8,True)
def amp(x,y,name,minus,plus,out,ot=False):
    # left inputs at y±12; output at x+74
    wire((x,y-35),(x,y+35),(x+74,y),(x,y-35))
    tx(x+6,y+9,'−',11,True);tx(x+6,y-16,'+',11,True)
    tx(x-13,y+15,str(minus),7,False,gray);tx(x-13,y-25,str(plus),7,False,gray)
    tx(x+75,y+5,str(out),7,False,gray);center(x+30,y-3,name,9,True)
def heading(page,title,subtitle):
    c.setFillColor(ink);c.rect(0,H-74,W,74,stroke=0,fill=1)
    tx(32,H-31,'NICOSYNTH  /  BIONIC  /  R01',11,True,white);tx(32,H-56,title,19,True,white)
    tx(32,H-91,subtitle,9,False,gray)
    wire((30,29),(W-30,29));tx(32,14,'R01 • prototype à valider sur paillasse • 19/12/2026',8,False,gray)
    tx(W-110,14,f'{page} / 3',8,False,gray)
def band(y,t):
    c.setFillColor(light);c.rect(30,y-5,W-60,22,stroke=0,fill=1);tx(38,y+2,t,11,True,blue)
heading(1,'Double VCA analogique — schéma d’une voie','Voie 1 dessinée ; voie 2 identique avec les références et broches de la page 2. Tous les GND sont communs.')
band(470,'1   Commande CV 0–5 V → courant de polarisation IABC')
# CV pot labelled block / direct wiring
label(38,442,'J2 TIP / CV1');wire((39,412),(72,412))
rect(72,386,88,52,light);center(116,423,'RV1 100k B',9,True);tx(77,407,'3',7);tx(146,407,'2',7);tx(110,391,'1',7)
wire((116,386),(116,373));gnd(116,373)
rh(160,280,412,'R1 47k');dot(280,412);label(247,422,'SUM1')
wire((280,412),(346,412));amp(346,400,'U2A',2,3,1)
# offset: named REF label and trim circuit elsewhere
wire((346,388),(310,388));label(278,377,'REF1')
wire((280,412),(280,450));ch(280,448,450,'C1 1nF');wire((448,450),(448,400),(420,400));dot(448,400)
rh(448,531,400,'R2 1k');dot(531,400);label(505,409,'BASE1')
# PNP transistor symbol labelled pins E/B/C with clearly explicit net names
rect(558,370,91,67,light);center(603,410,'Q1 2N3906',9,True);tx(564,397,'B',9,True);tx(603,426,'E',8,True);tx(627,380,'C',8,True)
wire((531,400),(558,400));wire((608,437),(608,450));label(588,455,'SUM1')
wire((649,381),(669,381));rh(669,762,381,'R3 15k');label(732,403,'IABC1');tx(683,366,'vers U1A broche 1',8,False,gray)
# D1 A=BASE and K=SUM
wire((531,400),(531,348));diode(531,613,348,'D1 1N4148');label(615,345,'SUM1')
# trim
label(39,327,'+V');rh(70,170,330,'R4 220k');rect(170,313,78,35,light);center(209,337,'RV2 1k',9,True);tx(175,326,'3',7);tx(234,326,'2',7);tx(203,316,'1',7);wire((209,313),(209,305));gnd(209,305);wire((248,330),(285,330));label(288,327,'REF1')
tx(365,325,'Réglage de fermeture : CV = 0 V, régler RV2 au silence.',9,True)
tx(365,310,'R3 limite le courant de l’OTA ; D1 protège la jonction B-E.',9,False,gray)
band(270,'2   Chaîne audio — atténuation, OTA et conversion courant/tension')
label(37,220,'J1 TIP / IN1');rh(42,180,209,'R5 100k');dot(180,209);wire((180,209),(260,209));label(184,221,'ATT1')
rv(180,209,157,'R6 220R',side=-1);gnd(180,157)
amp(260,197,'U1A OTA',4,3,5,True)
wire((260,185),(227,185),(227,165));rv(227,165,124,'R7 220R');gnd(227,124)
label(229,177,'POS1')
wire((290,218),(290,250));label(295,244,'IABC1 (1)')
wire((334,197),(405,197));label(347,208,'IOUT1');dot(405,197)
wire((405,197),(483,197));amp(483,185,'U2B',6,5,7)
wire((483,173),(460,173),(460,154));gnd(460,154)
wire((405,197),(405,251));rh(405,589,251,'R8 220k');wire((589,251),(589,185),(557,185));dot(589,185)
wire((405,197),(405,225));dot(405,225);ch(405,589,225,'C2 22pF');wire((589,225),(589,185));dot(589,225)
rh(589,721,185,'R9 1k');label(723,181,'J3 TIP / OUT1')
tx(37,86,'Les manchons des trois jacks vont à GND. Les entrées diode de l’OTA restent non connectées.',9,False,gray)
tx(37,70,'Les numéros près des triangles sont les broches physiques. Les noms de nets identiques doivent être reliés.',9,False,gray)
tx(37,53,'Couplage DC • entrée nominale ±5 V • gain proche de 1 à CV = 5 V (calcul nominal, à mesurer).',9,True,teal)
c.showPage()
heading(2,'Alimentation et correspondance des broches','Prototypage sur ±12 V Eurorack ; ne jamais connecter les rails ±12 V aux GPIO ou au module ESP32.')
band(469,'3   Alimentation commune aux deux voies')
label(40,430,'J7 broches 9,10');diode(155,303,427,'D3 1N5819');label(312,424,'+V')
label(40,381,'J7 broches 3–8');wire((155,378),(340,378));label(344,375,'GND')
label(40,335,'J7 broches 1,2');diode(155,303,332,'D4 1N5819',True);label(312,329,'−V')
for x,l,v in [(430,'C5','+V / GND'),(530,'C6','GND / −V')]:
    rect(x,398,85,42,light);center(x+42,424,l+' 10µF',9,True);center(x+42,410,v,8)
tx(427,386,'Broche + en premier ; 25 V minimum.',8,False,gray)
for i,x in enumerate((430,525,620,715),7):
    rect(x,330,78,36,light);center(x+39,350,f'C{i} 100nF',8,True);center(x+39,338,('+V' if i%2 else '−V')+' / GND',8)
tx(430,315,'C7,C8 près de U1 ; C9,C10 près de U2.',8,False,gray)
band(285,'4   Correspondance DIP et références de la seconde voie')
def tab(x,y,ws,heads,rows,step=16,z=8):
    c.setFillColor(light);c.rect(x,y-4,sum(ws),step,stroke=0,fill=1)
    xx=x
    for w,h in zip(ws,heads):tx(xx+4,y,h,z,True,blue);xx+=w
    for i,row in enumerate(rows):
        yy=y-(i+1)*step
        if i%2==1:c.setFillColor(HexColor('#f6f8fa'));c.rect(x,yy-3,sum(ws),step,stroke=0,fill=1)
        xx=x
        for w,t in zip(ws,row):tx(xx+4,yy,str(t),z);xx+=w
tab(34,262,[145,60,60],['Fonction U1 / LM13700','Voie 1','Voie 2'],[
('IABC','1','16'),('Entrée +','3','14'),('Entrée −','4','13'),('Sortie courant','5','12'),
('Diodes (NC)','2','15'),('Buffer IN (GND)','7','10'),('Buffer OUT (NC)','8','9'),('Alimentation','6 = −V','11 = +V')],15)
tab(318,262,[140,65,65],['Fonction U2 / TL074','Voie 1','Voie 2'],[
('CV : sortie','1','8'),('CV : entrée −','2','9'),('CV : entrée +','3','10'),('Audio : sortie','7','14'),
('Audio : entrée −','6','13'),('Audio : entrée + (GND)','5','12'),('Alimentation','4 = +V','11 = −V')],15)
tab(607,262,[87,90],['Voie 1','Voie 2'],[
('R1 à R9','R10 à R18'),('C1, C2','C3, C4'),('RV1, RV2','RV3, RV4'),('Q1, D1','Q2, D2'),('J1, J2, J3','J4, J5, J6'),('U1A, U2A/B','U1B, U2C/D')],15)
tx(34,107,'Les broches E/B/C du 2N3906 sont nommées : vérifier le brochage du fabricant avant soudure.',9,True)
tx(34,91,'NC = non connecté. Sur le LM13700, les entrées des buffers inutilisés sont à GND ; sorties NC.',9)
tx(34,75,'Le fichier connexions.csv énumère individuellement toutes les broches et les nets pour le câblage.',9)
tx(34,59,'IDC : vérifier physiquement détrompeur et fil rouge côté −12 V. C6 est polarisé : + sur GND.',9,True,teal)
c.showPage()
heading(3,'Nomenclature et premier essai','Quantités pour les deux voies ; résistances 1 % 1/4 W. Les composants traversants conviennent à la plaque à pastilles.')
# compact table 2 columns 
bomrows=[]
for (k,v,fp),refs in groups.items():bomrows.append((v,len(refs),' '.join(refs)))
# sort by component type in custom order
order=['LM13700N','TL074CN','2N3906','1N4148','1N5819','47k','1k','15k','220k','100k','220R','1nF','22pF','10uF / 25V','100nF / 50V','100k B','IDC 2x5','AUDIO IN','CV IN','AUDIO OUT']
# aggregate resistor 1k and trim 1k distinct
rows=[('LM13700N (DIP-16)',1,'U1'),('TL074CN (DIP-14)',1,'U2'),('2N3906 PNP',2,'Q1 Q2'),('1N4148',2,'D1 D2'),('1N5819',2,'D3 D4')]
for (k,v,fp),refs in groups.items():
    if k.startswith('Résistance'):rows.append((v[:-1]+' Ω' if v.endswith('R') else v+'Ω',len(refs),' '.join(refs)))
for (k,v,fp),refs in groups.items():
    if k.startswith(('Condensateur','Électrolytique')): rows.append((v,len(refs),' '.join(refs)))
rows += [('Potentiomètre 100k B',2,'RV1 RV3'),('Trimmer 1k',2,'RV2 RV4'),('Jack TS 3,5 mm',6,'J1–J6'),('IDC 2x5',1,'J7'),('Support DIP-16',1,'U1'),('Support DIP-14',1,'U2'),('Protoboard + fil',1,'')]
tab(34,469,[153,32,220],['Composant','Qté','Références'],rows,18,8)
# right panel
rect(460,92,345,385,light)
tx(474,452,'Montage et contrôle',14,True,blue)
notes=[
('1. Avant insertion des CI','Mesurer +V, −V et GND ; vérifier polarité des diodes','et des condensateurs. Continuité et absence de court-circuit.'),
('2. Mise sous tension limitée','Alim de laboratoire ±12 V, limite ~30–50 mA par rail.','Couper si courant anormal ou composant chaud.'),
('3. Fermeture du VCA','Signal sinusoïdal ~1 Vpp ; CV 0 V. Ajuster RV2/RV4','pour réduire au minimum le signal résiduel.'),
('4. Gain et niveaux','Injecter CV 5 V ; mesurer le gain et la distorsion,','puis augmenter à 10 Vpp si le résultat est correct.'),
('5. Validation pratique','Contrôler offset, bruit, diaphonie, oscillations et réponse','aux enveloppes ; ajuster si nécessaire avant intégration.')]
y=427
for a,b,d in notes:tx(474,y,a,10,True);tx(474,y-14,b,8.5);tx(474,y-26,d,8.5);y-=59
tx(474,113,'Dimensionnement : IABC ≈ 105 µA à CV = 5 V.',9,True,teal)
tx(474,101,'Le montage n’a pas été simulé ni essayé physiquement.',8,False,gray)
tx(34,50,'Référence technique : Texas Instruments LM13700, datasheet : ti.com/lit/ds/symlink/lm13700.pdf',8,False,gray)
c.showPage();c.save()
print('Generated:',len(parts),'components,',len(nets),'pin assignments')
