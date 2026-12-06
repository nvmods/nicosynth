#!/usr/bin/env python3
"""RC4: derive standard cards from frozen RC3 netlists. Run once on RC3 source tree."""
from pathlib import Path
import csv,json,collections,re,shutil
import machine as M
from kigen import Sheet,part,conn,PARTS
from boards import PRO
R=Path(__file__).resolve().parents[1]; K=R/'kicad'; A=R/'archive_rc3'; A.mkdir(exist_ok=True)
# Rebuild from archived original files when present; not for use on an approved board.
if (A/'tranche').exists():
 for d in A.iterdir():
  if d.is_dir() and d.name!='firmware_main': shutil.copytree(d,K/d.name,dirs_exist_ok=True)
 for p in (A/'firmware_main').glob('*'):shutil.copy2(p,R/'firmware/main'/p.name)
else:
 (A/'firmware_main').mkdir(exist_ok=True)
 for n in ('config.h','shift_bus.cpp','patch_matrix.cpp'):shutil.copy2(R/'firmware/main'/n,A/'firmware_main'/n)
def write(p,header,rows):
 with p.open('w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f,delimiter=';');w.writerow(header);w.writerows(rows)
def read(b):
 d=K/b;cs=list(csv.DictReader((d/f'{b}_components.csv').open(encoding='utf-8-sig'),delimiter=';')); ns=collections.defaultdict(dict)
 for r in csv.DictReader((d/f'{b}_nets.csv').open(encoding='utf-8-sig'),delimiter=';'):ns[r['Reference']][int(r['Pin'])]=r['Net']
 return cs,ns
def save(s,b):
 d=K/b;d.mkdir(exist_ok=True);s.save(d/f'{b}.kicad_sch');(d/f'{b}.kicad_pro').write_text(PRO%b);(d/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "PATCHCORE") (type "KiCad") (uri "${KIPRJMOD}/../PATCHCORE.pretty") (options "") (descr "Candidates a qualifier")))\n')
def add(s,ref,nets,value=None,sym=None):s.place(sym or 'RC4_Conn_'+str(len(nets)),0,0,value,ref,dict(enumerate(nets,1)))
def two(s,sym,ref,v,a,b):s.two_pin(sym,0,0,v,a,b,reference=ref)
conn('RC4_Group_IDC',40,fp='Connector_IDC:IDC-Header_2x20_P2.54mm_Vertical')
for n in range(2,35):conn('RC4_Conn_'+str(n),n,fp=f'Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical')
for n in (2,3,4,5):part('RC4_Term_'+str(n),'J','Terminal for off-board organ; mechanical footprint not qualified',f'PATCHCORE:PATCHCORE_Terminal_{n}',[(i+1,str(i+1),'passive','L') for i in range(n)])
part('RC4_Jack','J','PJ301M-12 candidate; T/S/N logical pins', 'PATCHCORE:PATCHCORE_PJ301M12',[(1,'TIP','passive','L'),(2,'SLEEVE','passive','L'),(3,'NORMAL','passive','L')]);part('RC4_LED','D','LED 3mm candidate','PATCHCORE:PATCHCORE_LED3',[(1,'K','passive','L'),(2,'A','passive','L')])
def copy_part(s,r,ns):
 sym=r['Symbol']; fp=r['Footprint']; assert sym in PARTS,sym
 if PARTS[sym]['fp']!=fp:
  new=sym+'_RC4_'+r['Reference'];PARTS[new]=dict(PARTS[sym],fp=fp);sym=new
 s.place(sym,0,0,r['Value'],r['Reference'],ns)
def sheet(title):return Sheet(title,rev='V4.5-RC4')
# archive entire obsolete cards (including old routed candidates) outside active Kicad tree
for b in ['tranche','backplane','facade_patch']+['panel_'+t['key'].lower() for t in M.TRANCHES]:
 shutil.copytree(K/b,A/b,dirs_exist_ok=True)
# build integrated tranche, exact RC3 controls and connectors, new logical patch chain separate from existing controls.
cs,ns=read('tranche');s=sheet('Tranche universelle RC4 x16 - commandes et patch local')
for r in cs:copy_part(s,r,ns[r['Reference']])
for ref,serial_out,serial_in in [('J6','PATCH595_IN','PATCH165_OUT'),('J7','PATCH595_OUT','PATCH165_IN')]:add(s,ref,[serial_out,'GND',serial_in,'GND','PATCH_OE_N','GND'],ref+' chain patch (vers maitre)' if ref=='J6' else ref+' chain patch (vers tranche suivante)')
add(s,'J8',[f'DST{i}_TIP' for i in range(4)]+[f'SRC{i}_TIP' for i in range(4)]+['GND','GND'],'Patch facade 4 IN + 4 OUT')
add(s,'J9',['USB_OC_LOCAL','GND'],'USB OC sur TR15 uniquement')
q={16:'+3V3_DIGI',8:'GND',14:'PATCH595_IN',11:'IO_SHIFT_CLK',12:'SHIFT_LATCH',10:'+3V3_DIGI',13:'PATCH_OE_N',9:'PATCH595_OUT'}
for i,p in enumerate([15,1,2,3,4,5,6,7]):q[p]=f'PATCH_GATE{i}' if i<4 else None
s.place('74HC595',0,0,'74HC595 patch local','U5',q)
q={16:'+3V3_DIGI',8:'GND',10:'PATCH165_IN',1:'SHIFT_PL_N',2:'IO_SHIFT_CLK',15:'GND',9:'PATCH165_OUT',7:None}
for i,p in enumerate([11,12,13,14,3,4,5,6]):q[p]=f'DST{i}_LOGIC' if i<4 else 'USB_OC_LOCAL' if i==4 else '+3V3_DIGI'
s.place('74HCS165',0,0,'74HCS165 patch local','U6',q)
for i,n in enumerate(['PATCH_OE_N','PATCH165_IN','USB_OC_LOCAL']):two(s,'R',f'R{37+i}','100k' if i==0 else '10k',n,'+3V3_DIGI')
for i in range(4):
 two(s,'R',f'R{40+4*i}','100k',f'PATCH_GATE{i}','GND');two(s,'R_1206',f'R{41+4*i}','1k 1% 0.25W',f'SRC{i}_TIP',f'SRC{i}_DRAIN');s.place('2N7002',0,0,'2N7002 drain ouvert',f'Q{i+1}',{1:f'PATCH_GATE{i}',2:'GND',3:f'SRC{i}_DRAIN'})
 two(s,'R',f'R{42+4*i}','4.7k 1%',f'DST{i}_TIP',f'DST{i}_LOGIC');two(s,'R',f'R{43+4*i}','82k 1%',f'DST{i}_LOGIC','+3V3_DIGI');two(s,'C',f'C{36+i}','220pF',f'DST{i}_LOGIC','GND');s.place('BAT54S',0,0,'BAT54S clamp candidat',f'D{i+1}',{1:'GND',2:'+3V3_DIGI',3:f'DST{i}_LOGIC'})
for i in (34,35):two(s,'C',f'C{i}','100nF','+3V3_DIGI','GND')
s.text('J6/J7: chain patch distincte de la chaine LED/switch. Terminaison DS haute via R38 sur derniere carte. J9 USB OC seulement TR15.',0,0);save(s,'tranche')
# group distribution. pinout interleaves grounds; same board for all four groups.
cs,ns=read('backplane');common={5:'SPI_SCLK',7:'SPI_MOSI',9:'SPI_MISO',13:'MUX_S0',14:'MUX_S1',15:'MUX_S2',16:'MUX_S3',19:'SHIFT_CLK',20:'SHIFT_PL_N',25:'SHIFT_LATCH',29:'3V3D',31:'3V3A',33:'3V3A'}
grp=['SPI_SCLK','GND','SPI_MOSI','GND','SPI_MISO','GND','MUX_S0','MUX_S1','MUX_S2','MUX_S3','SHIFT_CLK','GND','SHIFT_PL_N','SHIFT_LATCH','LED_IN','GND','LED_OUT','SW_IN','SW_OUT','GND','CS0','CS1','CS2','CS3','3V3D','GND','3V3D','GND','3V3A','GND','3V3A','GND','GND','GND']+['GND']*6
s=sheet('Distribution RC4 4 tranches - x4')
add(s,'J1',grp,'Depuis carte maitre groupe 0 a 3 (IDC 40)','RC4_Group_IDC')
for i in range(4):
 n={p:'GND' for p in (2,4,6,8,10,12,17,23,28,30,32,34)};n.update(common);n.update({11:f'CS{i}',21:f'SW_{i+1}' if i<3 else 'SW_IN',22:f'SW_{i}' if i>0 else 'SW_OUT',26:f'LED_{i}' if i else 'LED_IN',27:f'LED_{i+1}' if i<3 else 'LED_OUT'})
 # 1/3 were unused +5V on tranche; no power carried. Reserved 18/24 NC.
 add(s,f'J{i+2}',[n.get(p) for p in range(1,35)],f'Tranche locale {i}','Conn_2x17_IDC')
for i,n in enumerate(['3V3D','3V3A']):two(s,'CP',f'C{i+1}','22uF',n,'GND')
save(s,'distribution')
s=sheet('Carte maitre RC4 - quatre groupes identiques')
for r in cs:
 ref=r['Reference'];
 if ref.startswith('J') and 15<=int(ref[1:])<=30:continue
 copy_part(s,r,ns[ref])
for i in range(4):
 lo=ns[f'J{15+4*i}'];hi=ns[f'J{18+4*i}'];mp={v:lo[k] for k,v in common.items()};mp.update({'GND':'GND','LED_IN':lo[26],'LED_OUT':hi[27],'SW_IN':hi[21],'SW_OUT':lo[22],**{f'CS{k}':ns[f'J{15+4*i+k}'][11] for k in range(4)}})
 add(s,f'J{40+i}',[mp[x] for x in grp],f'Distribution groupe {i} (IDC 40)','RC4_Group_IDC')
s.text('J31 ancien connecteur patch: adaptateur vers J6 TR0; USB_OC_N vers J9 TR15. Pin 7 non raccordee au faisceau.',0,0);save(s,'backplane')
# Universal passive panel: terminals for unknown mechanics, 8 identical jacks, 4 source LED positions.
s=sheet('Façade universelle RC4 x16 - peuplement selon module')
add(s,'J1',['+3V3_PATCH','GND']+[f'CTRL_RAW{i}' if i<12 else None for i in range(16)]+['+3V3_PATCH','GND'],'TR J3')
add(s,'J2',[f'SW{i}' for i in range(8)]+['GND','GND'],'TR J4')
add(s,'J3',[f'DST{i}_TIP' for i in range(4)]+[f'SRC{i}_TIP' for i in range(4)]+['GND','GND'],'TR J8')
add(s,'J4',[f'LED{i}' if i<4 else None for i in range(8)]+['GND','GND'],'TR J5')
for i in range(12):add(s,f'RV{i+1}',['GND',f'CTRL_RAW{i}','+3V3_PATCH'],f'Pot/fader voie {i}','RC4_Term_3')
for i in range(8):add(s,f'SW{i+1}',[f'SW{i}','GND'],f'Switch {i}','RC4_Term_2')
for i in range(4):
 add(s,f'JI{i+1}',[f'DST{i}_TIP','GND',None],f'Patch IN {i}','RC4_Jack');add(s,f'JO{i+1}',[f'SRC{i}_TIP','GND',None],f'Patch OUT {i}','RC4_Jack');add(s,f'DOUT{i+1}',['GND',f'LED{i}'],f'LED source {i}','RC4_LED')
save(s,'panel_universel')
# Extensions: terminal interface with individual cables into universal panel, no parallel pots.
s=sheet('Extension faders x3 - 4 voies, terminaux en attente empreinte')
for i in range(4):
 n=['GND',f'FADER{i}','3V3A'];add(s,f'J{i+1}',n,f'Vers RV {i}','RC4_Term_3');add(s,f'RV{i+1}',n,f'Fader {i} B10K','RC4_Term_3')
save(s,'panel_faders')
s=sheet('Extension sequenceur x2 - 8 pas et LED MAX7219')
for i in range(8):
 n=['GND',f'STEP{i}','3V3A'];add(s,f'RV{i+1}',n,f'Pot pas {i}','RC4_Term_3');add(s,f'J{i+1}',n,f'Vers RV {i}','RC4_Term_3');n=[f'BTN{i}','GND'];add(s,f'SW{i+1}',n,f'Bouton pas {i}','RC4_Term_2');add(s,f'J{10+i}',n,f'Vers SW {i}','RC4_Term_2');add(s,f'D{i+1}',['DIG',f'SEG{i}'],f'LED pas {i}','RC4_LED')
add(s,'J20',[f'SEG{i}' for i in range(8)]+['DIG','DIG'],'MAX7219 J2 ou J3');save(s,'panel_steps')
s=sheet('Extension CV reelle x1 - 4 IN / 4 OUT')
for i in range(8):
 n=[f'CV{i}','GND','GND' if i<4 else None];add(s,f'CV{i+1}',n,f'CV {i}','RC4_Jack');add(s,f'J{i+1}',n,f'CVIO J{6+2*i if i<4 else 7+2*(i-4)}','RC4_Term_3')
save(s,'panel_cv_reel')
# physical/firmware mapping: byte per tranche; enum ordering preserved.
src=[None]*36; dst=[];pop=[]
for i,t in enumerate(M.TRANCHES):
 for b,v in enumerate(t['outs']):src[v-1]=i*8+b
 for b,v in enumerate(t['ins']):dst.append(i*8+b)
 nc=len(M.controls(t))-len(t.get('adc_inputs',[])); sw=len(t['switches']); pop.append([i,t['key'],nc,sw,len(t['ins']),len(t['outs']),','.join(str(v) for v in t['outs']),','.join(x[0] for x in M.controls(t)[:nc]),','.join(t['switches']),','.join(x[0] for x in t['ins'])])
assert None not in src and len(dst)==57
write(R/'docs/PEUPLEMENT_RC4.csv',['Tranche','Module','Analogiques','Switches','Patch IN','Patch OUT','IDs sources (ordre JO)','Commandes (ordre RV)','Switches (ordre SW)','Destinations (ordre JI)'],pop)
write(R/'docs/PATCH_MAPPING_RC4.csv',['Type','ID logique base 0','Octet local','Bit'],[(k,j,v//8,v%8) for k,vs in [('Source',src),('Destination',dst)] for j,v in enumerate(vs)])
fw=R/'firmware/main';p=fw/'patch_layout_rc4.h';p.write_text('#pragma once\n#include <array>\n#include <cstdint>\nnamespace patch_layout {\ninline constexpr std::array<uint8_t,36> source_bits = {'+','.join(map(str,src))+'};\ninline constexpr std::array<uint8_t,57> dest_bits = {'+','.join(map(str,dst))+'};\ninline constexpr int usb_oc_bit = 15*8+4;\n}\n')
p=fw/'config.h';t=p.read_text();t=re.sub(r'constexpr int kPatchSourceBytes\s*=.*?;', 'constexpr int kPatchSourceBytes = kNumTranches;',t);t=re.sub(r'constexpr int kPatchDestBytes\s*=.*?;', 'constexpr int kPatchDestBytes = kNumTranches;',t);t=re.sub(r'constexpr int USB_OC_PATCH_SPARE_BIT\s*=.*?;', 'constexpr int USB_OC_PATCH_SPARE_BIT = 15*8+4;',t);t=t.replace('    (kInputChainBytes > kOutputChainBytes) ? kInputChainBytes : kOutputChainBytes;', '    (((kInputChainBytes > kOutputChainBytes) ? kInputChainBytes : kOutputChainBytes) + 3) & ~3;');t=t.replace('// 5\n','// 16\n').replace('// 8\n','// 16\n').replace('// 25\n','// 33\n').replace('// 24\n','// 35\n').replace('16 LED + 5 scan patch','16 LED + 16 scan patch').replace('// bit 57, premier bit 74HCS165 libre','// TR15 patch bit D4 (USB OC)');p.write_text(t)
p=fw/'shift_bus.cpp';t=p.read_text().replace('#include "shift_bus.h"','#include "shift_bus.h"\n#include "patch_layout_rc4.h"').replace('patch_drive[size_t(source / 8)] = uint8_t(1u << (source % 8));','{ const auto bit = patch_layout::source_bits[size_t(source)];\n      patch_drive[size_t(bit / 8)] = uint8_t(1u << (bit % 8)); }');t=t.replace('PATCH0..PATCH4','PATCH0..PATCH15');p.write_text(t)
p=fw/'patch_matrix.cpp';t=p.read_text().replace('#include "patch_matrix.h"','#include "patch_matrix.h"\n#include "patch_layout_rc4.h"').replace('const int byte = hw::kPatchInputOffset + destination / 8;\n  const int bit = destination % 8;','const int physical = patch_layout::dest_bits[size_t(destination)];\n  const int byte = hw::kPatchInputOffset + physical / 8;\n  const int bit = physical % 8;');p.write_text(t)
# archive old design boards, remove old routed files for changed boards to prevent accidental manufacturing.
for b in ['facade_patch']+['panel_'+t['key'].lower() for t in M.TRANCHES]:shutil.rmtree(K/b)
for b in ['tranche','backplane','distribution','panel_universel','panel_faders','panel_steps','panel_cv_reel']:
 for p in (K/b).glob('*'): 
  if p.suffix=='.kicad_pcb' or p.name.endswith('.json'):p.unlink()
print('RC4 schematic and mapping generation complete')
