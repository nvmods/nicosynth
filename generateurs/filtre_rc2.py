"""SSI2164 Rev 3.4 fig 12, mono bench core, independent of the digital insert."""
from kigen import Sheet,part,PARTS
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
part('DG409DY-E3','U','Vishay dual 4:1 +/-12V TTL','Package_SO:SOIC-16_3.9x9.9mm_P1.27mm',[(i,n,'passive','L' if i<=8 else 'R') for i,n in enumerate(['A0','EN','V-','S1a','S2a','S3a','S4a','Da','Db','S4b','S3b','S2b','S1b','V+','GND','A1'],1)])
part('C_FILM','C','Film 5mm pitch','Capacitor_THT:C_Rect_L7.2mm_W3mm_P5.00mm',[(1,'~','passive','L'),(2,'~','passive','R')])
def build():
 s=Sheet('PATCHCORE RC2 - SSI2164 KHN 3 poles - prototype mono',rev='V4.5-RC2')
 def p(sym,ref,nets,value=None):return s.place(sym,0,0,value=value,reference=ref,nets=nets)
 def r(v,a,b,ref=None):return s.two_pin('R',0,0,v,a,b,reference=ref)
 def c(v,a,b,ref=None):return s.two_pin('C',0,0,v,a,b,reference=ref)
 p('Conn_01x03','J1',{1:'+12VA',2:'GND',3:'-12VA'},'Power +/-12V')
 p('Conn_01x08','J2',{1:'+3V3',2:'GND',3:'SCLK',4:'MOSI',5:'CS_N',6:'SEL0',7:'SEL1',8:'GND'},'SPI + mode 00 DRY 01 LP 10 BP 11 HP')
 p('Conn_01x04','J3',{1:'SEND',2:'GND',3:'RETURN',4:'GND'},'Mono send/return line')
 p('Conn_01x05','J4',{1:'HP',2:'UBP',3:'LBP',4:'LP',5:'GND'},'Test taps high impedance only')
 p('SSI2164','U1',{1:None,2:'I1',3:'CV_F',4:'O1',5:'O2',6:'CV_F',7:'I2',8:'GND',9:'-12VA',10:'I3',11:'CV_F',12:'O3',13:'Q_SUM',14:'CV_Q',15:'I4',16:'+12VA'})
 # Four opamp units in each package: (out,-,+).
 def op(ref,units):
  n={4:'+12VA',11:'-12VA'}
  for pins,nets in zip([(1,2,3),(7,6,5),(8,9,10),(14,13,12)],units):n.update(dict(zip(pins,nets)))
  p('TL074',ref,n,'TL074IDR')
 op('U2',[('HP','HP_SUM','GND'),('UBP','O1','GND'),('LBP','O2','GND'),('LP','O3','GND')])
 op('U3',[('Q_FB','Q_SUM','GND'),('Q_DRV','Q_NEG','Q_POS'),('CV_F','CV_F','F_RC'),('CV_Q','CV_Q','Q_RC')])
 op('U4',[('BP','BP_NEG','BP_POS'),('BUF','BUF','MUX_OUT'),('SPARE1','SPARE1','GND'),('SPARE2','SPARE2','GND')])
 p('MCP4822','U5',{1:'+3V3',2:'CS_N',3:'SCLK',4:'MOSI',5:'GND',6:'Q_RAW',7:'GND',8:'F_RAW'},'MCP4822-E/SN')
 p('DG409DY-E3','U6',{1:'SEL0',2:'+3V3',3:'-12VA',4:'DRY',5:'LP',6:'BP',7:'HP',8:'MUX_OUT',9:None,10:'GND',11:'GND',12:'GND',13:'GND',14:'+12VA',15:'GND',16:'SEL1'})
 # Input AC coupling: nonpolar film. Figure 12 core follows verbatim by net.
 p('C_FILM','C1',{1:'SEND',2:'DRY'},'2.2uF film 50V P5 (check body)')
 r('100k','DRY','GND','R1');r('33k 1%','DRY','HP_SUM','R2');r('33k 1%','HP','HP_SUM','R3');r('33k 1%','Q_FB','HP_SUM','R4')
 for i,src in enumerate(['HP','UBP','LBP'],1):
  dst=['UBP','LBP','LP'][i-1];r('33k 1%',src,f'I{i}');r('220R',f'I{i}',f'RC{i}');c('1200pF C0G',f'RC{i}','GND');c('220pF C0G',f'O{i}',dst)
 r('3.3k','LP','CLAMP');r('33k 1%','CLAMP','Q_SUM');r('30k 1%','Q_FB','Q_SUM')
 p('Zener','D1',{1:'Z_MID',2:'CLAMP'},'BZT52C2V7');p('Zener','D2',{1:'Z_MID',2:'GND'},'BZT52C2V7')
 r('36.3k 0.1%','Q_SUM','Q_DRV');r('33k 1%','Q_DRV','Q_NEG');r('33k 1%','LBP','Q_NEG');r('33k 1%','UBP','Q_POS');r('33k 1%','Q_POS','GND')
 r('22k 1%','Q_DRV','I4');r('220R','I4','RC4');c('1200pF C0G','RC4','GND')
 r('330k','Q_SUM','DIODE_A');p('D_1N4148W','D3',{1:'DIODE_A',2:'DIODE_REF'},'1N4148W');p('D_1N4148W','D4',{1:'DIODE_REF',2:'DIODE_A'},'1N4148W')
 r('33k 1%','Q_DRV','DIODE_REF');r('33k 1%','DIODE_REF','GND');c('220pF C0G (tune Cx)','Q_DRV','DIODE_REF')
 # Non-inverting sum BP = UBP+LBP.
 r('100k 1%','UBP','BP_POS');r('100k 1%','LBP','BP_POS');r('33k 1%','BP','BP_NEG');r('33k 1%','BP_NEG','GND')
 r('100k','MUX_OUT','GND');r('100R','BUF','RETURN')
 for raw,flt in [('F_RAW','F_RC'),('Q_RAW','Q_RC')]:r('1k',raw,flt);c('470nF X7R',flt,'GND')
 r('10k','CS_N','+3V3');r('100k','SEL0','GND');r('100k','SEL1','GND')
 # One local bypass pair per analog IC, DAC 3.3V local; negative caps correctly polarized.
 for ref in ['U1','U2','U3','U4','U6']:
  c('100nF 50V','+12VA','GND');c('100nF 50V','-12VA','GND')
 c('100nF','+3V3','GND');c('10uF 10V','+3V3','GND')
 p('CP','C90',{1:'+12VA',2:'GND'},'22uF 25V');p('CP','C91',{1:'GND',2:'-12VA'},'22uF 25V')
 s.text('Fig.12 SSI2164 rev 3.4. VFC 0..2V, Q 0..1.75V nominal. MODE open = AB.',0,0)
 s.text('DG409 mode 00 DRY; 01 LP; 10 BP; 11 HP. Prototype mono, external line send/return only. Not a complete DSP insert.',0,0)
 s.text('Do not connect live with missing +/-12V. Cx 220pF initial; measure oscillation and calibrate.',0,0)
 s.save(ROOT/'kicad/carte_analogique/carte_analogique.kicad_sch');return s
if __name__=='__main__':build()
