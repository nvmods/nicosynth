#!/usr/bin/env python3
"""NicoSynth Performance R01-PB: coordinate-accurate isolated-pad perfboard.
Requires Python 3 + reportlab. No physical testing implied."""
from pathlib import Path
from collections import defaultdict, Counter
import csv, json, math
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
ROOT=Path(__file__).resolve().parent
W,H=36,56
parts=[]
def add(ref,description,group,pins,body=None):
    parts.append(dict(ref=ref,description=description,group=group,pins=[dict(pin=str(p),x=x,y=y,net=n) for p,x,y,n in pins],body=body))
def dip(ref,description,group,x,y,nets):
    n=len(nets);h=n//2
    add(ref,description,group,[(i+1,x if i<h else x+3,y+i if i<h else y+n-i-1,v) for i,v in enumerate(nets)],(x+.5,y-.45,x+2.5,y+h-.55,'dip'))
def header(ref,description,group,x,y,nets):
    add(ref,description,group,[(i+1,x+i,y,v) for i,v in enumerate(nets)],(x-.45,y-.45,x+len(nets)-.55,y+.45,'header'))
def axial(ref,value,group,x1,y1,x2,y2,n1,n2,typ='res'):
    add(ref,value,group,[(1,x1,y1,n1),(2,x2,y2,n2)],(x1,y1,x2,y2,typ))
# Exact Espressif DevKitC-1 44 pin: left J1, right J3, antenna towards row 1.
j1=['3V3','3V3','NC','SDA','SCL','MIDI_TX','CLOCK_GPIO','HOLD_SW','PLAY_SW','STOP_SW','NC','RESET_GPIO','NC','NC','USB_EN','USB_OC','ENC_A','ENC_B','ENC_SW','MODE_SW','5V','GND']
j3=['GND','NC','NC','NC','NC','NC','NC','NC','NC','NC','NC','NC','NC','NC','NC','NC','NC','NC','USB_DP_MCU','USB_DM_MCU','GND','GND']
# Only use first 3V3 and two nearby grounds; pin 2 3V3 already internally joined.
j1[1]='NC'
j3[0]='NC';j3[21]='NC'
add('U1','ESP32-S3-DevKitC-1 44 broches','PWR',[(f'J1.{i+1}',8,3+i,n) for i,n in enumerate(j1)]+[(f'J3.{i+1}',17,3+i,n) for i,n in enumerate(j3)],(7.5,2.1,17.5,27.15,'module'))
# USB host: TPS2051B SOIC-8 on 0.3-inch SOIC→DIP adapter
dip('U2','TPS2051B + adaptateur SOIC-8/DIP','USB',26,15,['GND','5V','5V','USB_EN','USB_OC','VBUS_HOST','VBUS_HOST','VBUS_HOST'])
header('JUSB','USB-A femelle / breakout','USB',21,24,['VBUS_HOST','USB_DM','USB_DP','GND','GND'])
axial('R1','22 ohms','USB',18,21,20,21,'USB_DP_MCU','USB_DP')
axial('R2','22 ohms','USB',18,22,20,22,'USB_DM_MCU','USB_DM')
axial('R3','100k','USB',21,17,24,17,'USB_EN','GND')
axial('R4','10k','USB',31,18,34,18,'USB_OC','3V3')
axial('C1','100nF','USB',26,13,28,13,'5V','GND','cap')
axial('C2','120uF / 10V','USB',31,23,33,23,'VBUS_HOST','GND','electro')
axial('C3','100nF','USB',31,24,33,24,'VBUS_HOST','GND','cap')
# I2C bus, accessible connectors (modules themselves elsewhere / nylon posts)
header('JDAC','MCP4728 breakout, 3.3V','I2C',7,29,['GND','3V3','SCL','SDA','GND','VA','VB','VC','VD'])
header('JOLED','SSD1306 I2C, 3.3V','I2C',4,27,['GND','3V3','SCL','SDA'])
axial('R5','4.7k OPTION','I2C',5,30,8,30,'3V3','SDA')
axial('R6','4.7k OPTION','I2C',5,31,8,31,'3V3','SCL')
header('JCTRL','Encodeur + 4 boutons','CTRL',22,6,['ENC_A','ENC_B','ENC_SW','MODE_SW','HOLD_SW','PLAY_SW','STOP_SW','GND'])
# Analog: 1 + 4.99k/10k gain = 1.499; output resistor OUT -> jack.
dip('U3','MCP6004-I/P DIP14','CV',12,34,['OPA','FBA','VA','5V','VB','FBB','OPB','OPC','FBC','VC','GND','VD','FBD','OPD'])
for i,(ch,positions) in enumerate(zip('ABCD',[
  [(7,34,10,34),(7,35,10,35),(7,33,10,33)],
  [(7,39,10,39),(7,38,10,38),(7,40,10,40)],
  [(17,40,20,40),(17,39,20,39),(17,41,20,41)],
  [(17,34,20,34),(17,35,20,35),(17,33,20,33)]
])):
    for j,(coords,value,nets) in enumerate(zip(positions,['4.99k 1%','10k 1%','1k'],[(f'OP{ch}',f'FB{ch}'),(f'FB{ch}','GND'),(f'OP{ch}',f'CV{i+1}')])):
        axial(f'R{7+3*i+j}',value,'CV',*coords,*nets)
axial('C4','100nF','CV',16,37,18,37,'5V','GND','cap')
# MIDI transmitter + 0/5V pulses.
dip('U4','74AHCT125 DIP14','MIDI',26,32,['GND','MIDI_TX','MIDI_DRV','GND','CLOCK_GPIO','CLOCK_DRV','GND','RESET_DRV','RESET_GPIO','GND','NC','GND','5V','5V'])
axial('R19','10k','MIDI',21,32,24,32,'MIDI_TX','3V3')
axial('R20','100k','MIDI',21,33,24,33,'CLOCK_GPIO','GND')
axial('R21','100k','MIDI',21,34,24,34,'RESET_GPIO','GND')
axial('R22','220 ohms','MIDI',30,34,33,34,'MIDI_DRV','DIN5')
axial('R23','220 ohms','MIDI',30,35,33,35,'5V','DIN4')
axial('R24','1k','MIDI',30,36,33,36,'CLOCK_DRV','CLOCK')
axial('R25','1k','MIDI',30,37,33,37,'RESET_DRV','RESET')
axial('C5','100nF','MIDI',27,30,29,30,'5V','GND','cap')
header('JMIDI','DIN 5 broches, vers CM1A','MIDI',30,45,['DIN5','DIN4','GND'])
header('JOUT','CV / CLOCK / RESET (jacks TS)','CV',7,46,['CV1','CV2','CV3','CV4','CLOCK','RESET','GND','GND'])
# 5V regulated external supply only (not the rack)
header('JPOWER','Entrée 5V DC régulée','PWR',6,49,['RAW5','GND'])
axial('F1','PTC 1.5A hold','PWR',6,51,6,54,'RAW5','5V','fuse')
axial('C6','470uF / 10V','PWR',8,52,10,52,'5V','GND','electro')
axial('C7','100nF','PWR',8,54,10,54,'5V','GND','cap')
# Dedicated tinned bus wires, underside. Pins within y=1..56.
rails=[('GND',(1,2),(1,55)),('5V',(2,2),(2,55)),('3V3',(3,2),(3,55)),('GND',(36,2),(36,55))]
bycoord={};byref={};bynet=defaultdict(list)
for c in parts:
    for p in c['pins']:
        xy=p['x'],p['y'];assert 1<=xy[0]<=W and 1<=xy[1]<=H
        assert xy not in bycoord,(c['ref'],xy,bycoord.get(xy))
        assert xy[0] not in [1,2,3,36],(c['ref'],xy,'rail')
        bycoord[xy]=(c,p)
        byref[(c['ref'],p['pin'])]=(xy,p['net'])
        if p['net']!='NC':bynet[p['net']].append((xy,c['ref']+'.'+p['pin'],c['group']))
# Named colour groups; use point-to-point INSULATED wires, no strip cuts.
palette={'PWR':'#C33D34','USB':'#078F98','I2C':'#9458C6','CTRL':'#6A4D9C','CV':'#156ABD','MIDI':'#D97717'}
netcolors={'GND':'#50545C','5V':'#C33D34','3V3':'#C68D17','RAW5':'#C33D34','VBUS_HOST':'#C33D34'}
group_names={'PWR':'Alimentation','USB':'USB Host','I2C':'I2C : DAC et écran','CTRL':'Commandes','CV':'CV analogiques','MIDI':'MIDI, Clock, Reset'}
def group_for(net,entries):
    if net in ['RAW5','5V','3V3','GND']:return 'PWR'
    if net.startswith('USB') or net=='VBUS_HOST':return 'USB'
    if net in ['SDA','SCL']:return 'I2C'
    if net.startswith('ENC') or net.endswith('_SW'):return 'CTRL'
    if net.startswith(('MIDI','DIN','CLOCK','RESET')):return 'MIDI'
    return 'CV'
wires=[]
def wire(net,a,b,group):
    if a[0]==b[0]:return
    wires.append(dict(net=net,group=group,a=a[0],af=a[1],b=b[0],bf=b[1],color=netcolors.get(net,palette[group])))
def d(a,b):return abs(a[0][0]-b[0][0])+abs(a[0][1]-b[0][1])
# Power taps to nearest same-net bus. Do not daisy chain supply through IC pins.
for net,entries in bynet.items():
    if net in ['GND','5V','3V3']:
        if net=='GND':
            # Give USB data a local return, avoiding a loop through the long buses.
            local_names={'JUSB.4','JUSB.5','U2.1','C1.2','C2.2','C3.2'}
            dev=next(e for e in entries if e[1]=='U1.J3.21')
            anchor=next(e for e in entries if e[1]=='JUSB.4')
            wire(net,dev,anchor,'USB')
            rem=[e for e in entries if e[1] in local_names and e!=anchor]
            tree=[anchor]
            while rem:
                a,b=min(((a,b) for a in tree for b in rem),key=lambda ab:d(*ab))
                wire(net,a,b,'USB');tree.append(b);rem.remove(b)
            entries=[e for e in entries if e[1] not in local_names]
        for e in entries:
            (x,y),label,g=e
            rail=min([1,36],key=lambda z:abs(z-x)) if net=='GND' else (2 if net=='5V' else 3)
            wire(net,e,((rail,y),'RAIL '+net,g),g)
    else:
        group=group_for(net,entries)
        rem=entries[1:];tree=entries[:1]
        assert len(entries)>1,(net,entries)
        while rem:
            a,b=min(((a,b) for a in tree for b in rem),key=lambda ab:d(*ab))
            wire(net,a,b,group);tree.append(b);rem.remove(b)
wire('GND',((1,55),'RAIL GND gauche','PWR'),((36,55),'RAIL GND droit','PWR'),'PWR')
# Tie the 3.3V terminal to its isolated bus only; J1.21 gets +5V bus, not USB power.
assert byref['U1','J1.21'][1]=='5V'
# Sanity checks against the firmware and candidate target pinout.
pin_map={4:'SDA',5:'SCL',6:'MIDI_TX',7:'CLOCK_GPIO',8:'RESET_GPIO',9:'USB_EN',10:'USB_OC',11:'ENC_A',12:'ENC_B',13:'ENC_SW',14:'MODE_SW',15:'HOLD_SW',16:'PLAY_SW',17:'STOP_SW',19:'USB_DM_MCU',20:'USB_DP_MCU'}
header_gpio=[None,None,None,4,5,6,7,15,16,17,18,8,3,46,9,10,11,12,13,14,None,None]
for p,n in pin_map.items():
    if p in [19,20]:assert byref['U1','J3.20' if p==19 else 'J3.19'][1]==n
    else:assert byref['U1','J1.'+str(header_gpio.index(p)+1)][1]==n
# Graph connectivity validation incl. rails, all intended components and NC isolated.
for net,entries in bynet.items():
    graph=defaultdict(set)
    for w in wires:
        if w['net']==net:graph[w['a']].add(w['b']);graph[w['b']].add(w['a'])
    for n,a,b in rails:
        if n==net:
            coords=[(a[0],y) for y in range(a[1],b[1]+1)]
            for x,y in zip(coords,coords[1:]):graph[x].add(y);graph[y].add(x)
    seen=set();todo=[entries[0][0]]
    while todo:
        a=todo.pop()
        if a in seen:continue
        seen.add(a);todo+=list(graph[a]-seen)
    assert all(e[0] in seen for e in entries),(net,entries)
for w in wires:
    for xy in [w['a'],w['b']]:
        if xy in bycoord:assert bycoord[xy][1]['net']==w['net']
coord=lambda p:f'{p[0]:02d}:{p[1]:02d}'
# Stable wiring order by functional group, then by net.
order=['PWR','USB','MIDI','I2C','CV','CTRL']
wires.sort(key=lambda w:(order.index(w['group']),w['net'],w['a'],w['b']))
for i,w in enumerate(wires,1):w['id']=f'W{i:03d}'
def write_csv(name,head,rows):
    with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';');writer.writerow(head);writer.writerows(rows)
write_csv('implantation.csv',['Ref','Composant','Broche','Colonne','Ligne','Net'],[(c['ref'],c['description'],p['pin'],p['x'],p['y'],p['net']) for c in parts for p in c['pins']])
write_csv('fils.csv',['ID','Bloc','Net','Départ (col:lig)','Départ','Arrivée (col:lig)','Arrivée','Couleur'],[(w['id'],group_names[w['group']],w['net'],coord(w['a']),w['af'],coord(w['b']),w['bf'],w['color']) for w in wires])
write_csv('rails.csv',['Net','Départ col:lig','Fin col:lig'],[(n,coord(a),coord(b)) for n,a,b in rails])
# PDF graphics.
FONT='/usr/share/fonts/truetype/dejavu'
pdfmetrics.registerFont(TTFont('D',FONT+'/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DB',FONT+'/DejaVuSans-Bold.ttf'))
pdfmetrics.registerFont(TTFont('DM',FONT+'/DejaVuSansMono.ttf'))
path=ROOT/'NicoSynth_Performance_Protoboard_R01.pdf'
c=canvas.Canvas(str(path),pagesize=A4)
c.setTitle('NicoSynth Performance - montage protoboard R01-PB')
PW,PH=A4
navy='#102940';muted='#526271';line='#C7D3DD';accent='#047E90'
page=0
def text(x,y,t,size=9,font='D',color=navy):
    c.setFillColor(HexColor(color));c.setFont(font,size);c.drawString(x,y,t)
def right(x,y,t,size=9,font='D',color=navy):
    c.setFillColor(HexColor(color));c.setFont(font,size);c.drawRightString(x,y,t)
def para(x,y,t,width,size=9,leading=13,color=navy):
    for line_ in simpleSplit(t,'D',size,width):
        text(x,y,line_,size,'D',color);y-=leading
    return y
def start(title,sub):
    global page
    page+=1
    c.setFillColor(HexColor(navy));c.rect(0,PH-85,PW,85,fill=1,stroke=0)
    text(32,PH-24,'NICOSYNTH  |  PERFORMANCE R01-PB',9,'DB','#79D9DB')
    text(32,PH-49,title,19,'DB','#FFFFFF')
    text(32,PH-68,sub,9,'D','#C8D6E4')
    c.setStrokeColor(HexColor(line));c.line(32,35,PW-32,35)
    text(32,20,'Prototype non testé • pastilles isolées 2,54 mm • 19.12.2026',7,'D',muted)
    right(PW-32,20,f'{page:02d}',8,'DB',muted)
def end():c.showPage()
def bullet(x,y,head,body,width):
    text(x,y,head,10,'DB');return para(x,y-15,body,width,8.5,12,muted)-8
# Diagram coordinates. Real board 36 x 56 holes, 1:1 pitch via point unit.
P=7.20 # 2.54 mm exactly 7.2 pt
X=45;YT=PH-124
def board(mirror=False,highlight=None,show_wires=False):
    def xy(p):
        a,b=p;return X+(W-a if mirror else a-1)*P,YT-(b-1)*P
    c.setFillColor(HexColor('#F4F7F9'));c.setStrokeColor(HexColor('#7892A2'))
    c.roundRect(X-5,YT-(H-1)*P-5,(W-1)*P+10,(H-1)*P+10,5,fill=1,stroke=1)
    c.setFont('DM',4.6);c.setFillColor(HexColor(muted))
    for x in range(1,W+1):
        a,b=xy((x,1));c.drawCentredString(a,b+9,f'{x:02}')
    for y in range(1,H+1):
        a,b=xy((1,y));c.drawRightString(X-8,b-1.6,f'{y:02}')
    c.setFillColor(HexColor('#B9C9D1'))
    for x in range(1,W+1):
        for y in range(1,H+1):
            a,b=xy((x,y));c.circle(a,b,.85,fill=1,stroke=0)
    for n,a,b in rails:
        if mirror or not show_wires:
            ax,ay=xy(a);bx,by=xy(b);c.setStrokeColor(HexColor(netcolors[n]));c.setLineWidth(1.7)
            c.line(ax,ay,bx,by)
    # Body positions shown translucent-ish; when mirror, only footprint outlines.
    for p in parts:
        body=p['body'];group=p['group'];col=palette[group]
        if body:
            x1,y1,x2,y2,typ=body
            a,b=xy((x1,y1));e,f=xy((x2,y2))
            if typ in ['dip','header','module']:
                c.setStrokeColor(HexColor(col if not mirror else '#81919B'))
                c.setFillColor(HexColor('#E2E9EC' if mirror else '#DDE8EC'))
                if typ=='module' and not mirror:c.setFillColor(HexColor('#CBDDCB'))
                c.setLineWidth(.65)
                c.roundRect(min(a,e),min(b,f),abs(e-a),max(3,abs(f-b)),2,fill=0 if mirror else 1,stroke=1)
                if not mirror and typ in ['dip','module']:
                    c.setFont('DB',6);c.setFillColor(HexColor(navy));c.drawCentredString((a+e)/2,(b+f)/2,p['ref'])
                    if typ=='dip':
                        c.setFillColor(HexColor(navy));c.circle((a+e)/2,max(b,f)-1,1.3,fill=1,stroke=0)
                elif not mirror and typ=='header':
                    c.setFont('DB',5);c.setFillColor(HexColor(navy));c.drawCentredString((a+e)/2,max(b,f)+3,p['ref'])
            else:
                c.setStrokeColor(HexColor(col if not mirror else '#9DAAB2'));c.setLineWidth(.8);c.line(a,b,e,f)
                if not mirror:
                    c.setFillColor(HexColor('#FFFFFF'));c.setStrokeColor(HexColor(col));w=max(5,abs(a-e)*.56);h=max(5,abs(b-f)*.56)
                    if abs(a-e)>abs(b-f):c.roundRect((a+e-w)/2,(b+f-5)/2,w,5,1,fill=1,stroke=1)
                    else:c.roundRect((a+e-5)/2,(b+f-h)/2,5,h,1,fill=1,stroke=1)
                    # tiny component ID positioned above
                    c.setFillColor(HexColor(navy));c.setFont('DB',4.7);c.drawCentredString((a+e)/2,(b+f)/2+4,p['ref'])
        for pin in p['pins']:
            a,b=xy((pin['x'],pin['y']))
            if not mirror or not show_wires:
                c.setStrokeColor(HexColor('#A1ADB8'));c.setFillColor(HexColor('#FFFFFF' if pin['net']=='NC' else '#3B4D5C'))
                c.circle(a,b,1.6,fill=1,stroke=0)
    if show_wires:
        selected=[w for w in wires if w['group'] in highlight]
        for w in selected:
            a,b=xy(w['a']);e,f=xy(w['b'])
            c.setStrokeColor(HexColor(w['color']));c.setFillColor(HexColor(w['color']));c.setLineWidth(1.0)
            # Straight insulated wire, crossing never means junction. Slight bends omitted.
            c.line(a,b,e,f);c.circle(a,b,1.6,fill=1,stroke=0);c.circle(e,f,1.6,fill=1,stroke=0)
    return xy
def callout(x,y,ref,description):
    text(x,y,ref,9,'DB',accent);return para(x,y-12,description,PW-x-32,8,11,muted)-7
# PAGE 1: physical placement.
start('Implantation à l’échelle 1:1','Vue côté composants • plaque à pastilles indépendantes 100 × 160 mm')
board()
y=PH-113
for p,desc in [
 ('U1','ESP32-S3-DevKitC-1, 2 × 22 broches ; antenne vers le haut, ports USB en bas. Supports femelles : entraxe de 9 pas entre rangées.'),
 ('U2','TPS2051B SOIC-8 sur adaptateur DIP 300 mil. Encoche en haut.'),
 ('U3','MCP6004 DIP14 sur support, encoche en haut.'),
 ('U4','74AHCT125 DIP14 sur support, encoche en haut.'),
 ('JDAC / JOLED','Borniers ou barrettes vers modules câblés par étiquette, brochage générique non supposé.'),
 ('JUSB / JMIDI','USB-A femelle, prise DIN 5 déportées. Fils USB très courts.'),
 ('JOUT / JCTRL','Vers 6 jacks TS, encodeur et 4 boutons.'),
 ('JPOWER','5 V régulé externe, + puis GND; pas de rail Eurorack ±12 V.')]:
    y=callout(322,y,p,desc)
y=PH-548
text(32,y,'Légende et consignes de montage',11,'DB');y-=17
for t in [
 'Coordonnée = colonne:ligne. Exemple U3.1 = 12:34 ; U3.14 = 15:34. Les deux vues conservent les mêmes coordonnées.',
 'Vérifier au réglet : entraxe 2,54 mm, 36 × 56 trous utiles (88,9 × 139,7 mm entre centres extrêmes). Imprimer à 100 %, aucune mise à l’échelle.',
 'Fils isolés au verso, croisements sans liaison. Les rails ne sont PAS présents sur la plaque : les poser en fil étamé. Les modules et accessoires hors carte sont reliés par étiquette.',
 'Ce montage suppose le DevKitC-1 officiel à 44 broches (25,4 mm de largeur, 22,86 mm entre rangées); confirmer la sérigraphie de ton modèle avant de souder.'
]:
    y=para(32,y,'• '+t,PW-64,8.5,13)-5
# scale reference
c.setStrokeColor(HexColor(navy));c.setLineWidth(1);c.line(32,57,32+25.4*72/25.4,57);c.line(32,54,32,60);c.line(104,54,104,60);text(111,54,'25,4 mm (10 pas)',7,'D')
end()
# Wiring pages grouped. Right legend with instructions; exact list subsequent pages.
pages=[
 ('Alimentation et USB Host','PWR USB',[
 ('Étape 1 - rails','Poser 4 rails verticaux, colonnes 1 GND, 2 +5V, 3 +3.3V, 36 GND (lignes 02 à 55). Relier les deux GND par W de la ligne 55, isolé.'),
 ('Alimentation','JPOWER-1 +5V externe 2 A; JPOWER-2 masse. F1 fusible réarmable 1,5 A; C6 polarisé. DevKit 5V sur J1.21, 3V3 J1.1 en SORTIE.'),
 ('USB-A','JUSB-1 VBUS (après U2), 2 D−, 3 D+, 4 GND, 5 blindage GND si distinct. ID non utilisé. Prendre un breakout USB-A femelle à ESD si possible.'),
 ('U2 TPS2051B','IN pins 2/3, OUT pins 6/7/8, EN pin 4 sur GPIO9, OC pin 5 sur GPIO10 avec pull-up 3.3V, GND pin 1. C2 + sur VBUS.'),
 ('Attention','D− GPIO19, D+ GPIO20. Garder paire courte et rapprochée (2–3 cm après header si possible), laisser le port USB natif DevKit libre (pas de câble). Retour GND local JUSB-4 vers U1.J3.21. Aucun port PC connecté pendant l’alimentation externe.')]),
 ('Interface MIDI et sorties Clock/Reset','MIDI',[
 ('U4 74AHCT125','Alim pin14 +5V; pin7 GND. Les entrées TTL acceptent 3.3V. Ne pas substituer 74HC125 alimenté en 5V.'),
 ('DIN 5 broches','JMIDI-1 → DIN pin 5 (signal tamponné via 220R). JMIDI-2 → DIN pin 4 (+5V via 220R). JMIDI-3 → DIN pin 2 (blindage). Identifier les broches par numéro, pas par vue miroir. Pins 1/3 non connectées.'),
 ('Clock et Reset','GPIO7 → U4 canal 2; GPIO8 → canal 3. JOUT-5 = CLOCK, JOUT-6 = RESET. Masse des jacks sur JOUT-7/8. Sorties 0/5V, 1k série.'),
 ('Canal 4 inutilisé','OE4 (13) à 5V, A4 (12) à GND, Y4 (11) non connecté.'),
 ('CM1A','Relier MIDI OUT à MIDI IN du CM1A (pas THRU), mode mono et V-TRIG. Aucun jack pitch sur notre montage.')]),
 ('DAC et quatre CV','I2C CV',[
 ('MCP4728 (JDAC)','Alimenter le breakout en 3.3V, GND commun, SCL GPIO5, SDA GPIO4, LDAC à GND; VA..VD vers quatre entrées + du MCP6004. RDY non connecté. Adresse attendue 0x60; modifier le firmware si 0x64.'),
 ('MCP6004','Alimentation 5V (4), GND (11), C4 100nF. Voies A 1/2/3 ; B 7/6/5 ; C 8/9/10 ; D 14/13/12 (sortie / entrée − / entrée +).'),
 ('Gain','Sur chaque voie, 4.99k de sortie vers entrée −, 10k de entrée − à GND, 1k de sortie vers jack. Gain 1,499; environ 4.95V à vide, moins en charge. CV1..4 = CC1/74/71/11.'),
 ('Pull-up I2C','R5/R6 4.7k optionnelles. Les modules peuvent en posséder : ne monter que si nécessaire, toutes vers 3.3V jamais 5V.'),
 ('À vérifier','Mesurer chaque sortie à vide et avec 100k vers GND. Ce n’est pas un convertisseur de pitch ; ne pas relier deux sorties ensemble.')]),
 ('Boutons, encodeur et OLED','CTRL I2C',[
 ('JCTRL','1 A (GPIO11), 2 B (GPIO12), 3 contact poussoir (GPIO13), 4 MODE (GPIO14), 5 HOLD (GPIO15), 6 PLAY (GPIO16), 7 STOP (GPIO17), 8 GND.'),
 ('Encodeur','C commun à GND, S2 du poussoir à GND, A/B et S1 selon les étiquettes. Quatre boutons momentanés normalement ouverts, un contact à GND, l’autre vers JCTRL. Pull-ups internes.'),
 ('JOLED','1 GND, 2 3V3, 3 SCL, 4 SDA. SSD1306 I2C 128×64 à 0x3c. Vérifier la sérigraphie du module ; les fabricants inversent parfois les broches.'),
 ('Versions','En mode notes MIDI, le clavier / Launchpad peut déjà fonctionner sans boutons ni écran. Ajoute les commandes ensuite.'),
 ('Presets','Les fonctions sont identiques au firmware Performance R01 : MODE, HOLD, PLAY, STOP et menu par encodeur.')])
]
for title,groups,notes in pages:
    start(title,'Vue côté soudures (miroir) • seuls les fils du bloc sont affichés')
    board(True,groups.split(),True)
    y=PH-113
    for head,desc in notes:y=bullet(322,y,head,desc,PW-354)
    y=PH-548
    text(32,y,'Repérage des fils',11,'DB');y-=16
    y=para(32,y,'Les points colorés sont des soudures. Les traits sont des fils isolés; deux traits qui se croisent ne se touchent pas. Les rails restent visibles même si les fils d’alimentation du bloc sont sur une autre page. La liste de câblage à la fin donne tous les départs et toutes les arrivées, sans ambiguïté.',PW-64,9,13)
    for net,col in [('GND',netcolors['GND']),('5V',netcolors['5V']),('3V3',netcolors['3V3'])]+[(group_names[g],palette[g]) for g in groups.split() if g!='PWR']:
        c.setStrokeColor(HexColor(col));c.setLineWidth(2);c.line(32,y-4,56,y-4);text(64,y-7,net,8,'D');y-=17
    end()
# BOM and external wiring
start('Nomenclature et câblage déporté','Une alimentation 5 V, aucun convertisseur négatif, aucun PCB custom')
y=PH-110
bom=[
 ('1','Plaque 100 × 160 mm, pastilles isolées 2.54 mm (36 × 56 min utiles)'),
 ('1','ESP32-S3-DevKitC-1 officiel 44 broches + 2 barrettes femelles 22p'),
 ('1','TPS2051B SOIC-8 + adaptateur SOIC8/DIP 300 mil et support'),
 ('1','MCP4728 breakout 3.3V, adresse 0x60 (ou 0x64 si firmware adapté)'),
 ('1 + 1','MCP6004-I/P DIP14 et 74AHCT125 DIP14 + supports'),
 ('1 + 1','SSD1306 I2C 128×64 3.3V, encodeur EC11 avec poussoir'),
 ('4','Boutons poussoir NO'),
 ('1 / 1 / 6','USB-A femelle breakout, DIN 5 femelle, jacks TS 3.5 mm'),
 ('1 + 1','Alimentation 5V régulée 2A + PTC 1.5A hold'),
 ('2 / 2 / 6','R 22Ω / 220Ω / 1kΩ, 1/4 W'),
 ('4 / 6 / 3','R 4.99kΩ 1% / 10kΩ (4 × 1%) / 100kΩ'),
 ('2','R 4.7kΩ, pull-ups I2C optionnels'),
 ('5 / 1 / 1','C 100nF / 120µF ≥10V / 470µF ≥10V'),
 ('-','Fils isolés AWG26–28 signaux; AWG22–24 alimentation, fil étamé rails')
]
for qty,item in bom:
    text(32,y,qty,8.5,'DB');y=para(96,y,item,PW-128,8.5,12)-5
y-=5;text(32,y,'Connecteurs externes (les numéros sont ceux des barrettes du plan)',10,'DB');y-=16
external=[
 'JDAC 1 GND, 2 VCC, 3 SCL, 4 SDA, 5 LDAC, 6 VA, 7 VB, 8 VC, 9 VD. RDY libre.',
 'JOUT 1..4 CV1..CV4, 5 Clock, 6 Reset : chacun sur TIP du jack TS. Les 6 sleeves à GND sur 7/8.',
 'JUSB 1 VBUS, 2 D−, 3 D+, 4 GND, 5 blindage. JMIDI 1 DIN5, 2 DIN4, 3 DIN2.',
 'JCTRL 1 A, 2 B, 3 poussoir encodeur, 4 MODE, 5 HOLD, 6 PLAY, 7 STOP, 8 GND.'
]
for s in external:y=para(32,y,'• '+s,PW-64,8.5,12)-6
end()
# Wiring checklist: all explicit wires by group; paginate rows.
for group in order:
    rows=[w for w in wires if w['group']==group]
    for base in range(0,len(rows),30):
        start('Liste de soudure - '+group_names[group],f'Fils {base+1} à {min(base+30,len(rows))} sur {len(rows)} • coordonnées identiques recto/verso')
        y=PH-108
        for txt,x in [('OK',32),('ID / net',53),('Départ (col:lig / pin)',185),('Arrivée (col:lig / pin)',375)]:text(x,y,txt,8,'DB')
        y-=13
        for i,w in enumerate(rows[base:base+30]):
            if i%2==0:c.setFillColor(HexColor('#F0F5F7'));c.rect(32,y-8,PW-64,22,fill=1,stroke=0)
            c.setStrokeColor(HexColor('#6E7F89'));c.rect(32,y-3,7,7,fill=0,stroke=1)
            text(53,y,w['id'],7.5,'DB',w['color']);text(91,y,w['net'],7.5,'DM')
            text(185,y,coord(w['a']),8,'DM');text(233,y,w['af'],7,'D')
            text(375,y,coord(w['b']),8,'DM');text(423,y,w['bf'],7,'D')
            y-=22
        if base+30>=len(rows) and y>65:
            para(32,y-8,'Vérifier au multimètre la continuité de ce bloc et l’absence de court-circuit vers les rails; ne jamais souder sous tension.',PW-64,8.5,12,muted)
        end()
# Recette
start('Mise en service progressive','Faire fonctionner le MIDI d’abord ; ajouter les CV et commandes ensuite')
y=PH-112
steps=[
 ('1 • Hors tension','Insérer aucune puce; contrôler au multimètre chaque fil, les 4 rails, absence de continuité 5V/GND/3V3, polarité des condensateurs et DIN. Monter F1. Alimenter en 5V régulé limité en courant.'),
 ('2 • Alimentation et programmation','Mesurer 5V après F1. Débrancher le 5V externe et le clavier, retirer le DevKit de son support et flasher seul via USB-UART (ESP-IDF). Débrancher le PC, remettre le DevKit hors tension puis alimenter. Mesurer sa sortie 3V3.'),
 ('3 • USB et MIDI','Insérer U2 et U4 hors tension; vérifier VBUS 5V après boot et coupure si défaut; le clavier doit consommer au plus 500mA. Brancher un seul clavier ou Launchpad compatible USB MIDI 1.0, vérifier le MIDI OUT et le CM1A. Ne pas faire de court-circuit volontaire pour tester U2.'),
 ('4 • CV','Ajouter DAC et U3 hors tension; détecter 0x60 (ou adapter l’adresse). Envoyer CC 1, 74, 71 et 11 aux valeurs 0/64/127. Attendre environ 0/2.5/4.95V à vide, vérifier aussi à 100k. Si DAC non initialisé, tension potentiellement non nulle avant boot.'),
 ('5 • Commandes','Ajouter encodeur et boutons, écran, tester HOLD, STOP, presets. CLK/RESET doivent donner une impulsion 0/5V d’environ 5 ms, oscilloscope conseillé.'),
 ('6 • Eurorack','CM1A en mono et V-TRIG : CV1 de ce dernier au VCO (1V/oct), TRIG1 vers enveloppe. Les jacks de ce montage sont modulation uniquement. Relier manches TS à GND; commencer avec atténuation, jamais de sortie contre sortie.')
]
for h,t in steps:y=bullet(32,y,h,t,PW-64)
y-=5;text(32,y,'Limites et sources',10,'DB');y-=14
for t in [
 'Plan calculé et vérifié par connectivité, pas validé physiquement. La disposition des breakouts, le brochage USB-A/OLED, la longueur des fils, l’encombrement et la tenue ESD doivent être confirmés sur les pièces achetées.',
 'Les 4 CV unipolaires ne sont pas calibrées à 1V/oct; le 5V est choisi pour réduire la complexité. L’ESP32 n’utilise pas d’alimentation ±12V. Pas d’entrée MIDI DIN ni d’USB hub.',
 'Sources : Espressif ESP32-S3-DevKitC-1 v1.1 (guide + dimensions), TI TPS2051B et SN74AHCT125, Microchip MCP6004 et MCP4728, MIDI Association CA-033. Liens complets dans README.md.'
]:y=para(32,y,'• '+t,PW-64,8.1,11,muted)-5
end()
c.save()
print(f'{len(parts)} composants / connecteurs, {len(bycoord)} positions, {len(bynet)} nets, {len(wires)} fils + 4 rails; connectivité OK')
print('PDF',path)
