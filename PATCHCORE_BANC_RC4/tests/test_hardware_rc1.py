"""Vérifications des netlists générées et de la conversion électrique. Pas un ERC."""
import csv, sys, unittest, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'generateurs'))
from validate_kicad import parse,direct,sval

def rows(board,suffix):
    with (ROOT/'kicad'/board/(board+'_'+suffix+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f,delimiter=';'))
def pins(board,contains):
    parts=[p for p in rows(board,'components') if contains in p['Value']]
    return [{int(n['Pin']):n['Net'] for n in rows(board,'nets') if n['Reference']==p['Reference']} for p in parts]
class Tests(unittest.TestCase):
    def test_module_boot(self):
        esp,=pins('backplane','ESP32-S3-WROOM-1-N16R8')
        self.assertEqual([esp[n] for n in (27,36,37,35,12)],['BOOT_N','UART0_RX','UART0_TX','LOOPER_UART_TX','PATCH_OE_N'])
        self.assertEqual([esp[n] for n in (13,14)],['USB_DM_ESP','USB_DP_ESP'])
        self.assertEqual([esp[n] for n in (28,29,30)],['-','-','-'])
    def test_cvio(self):
        d=pins('cvio','MCP4822-E/SN');self.assertEqual(len(d),2)
        self.assertEqual({x[2] for x in d},{'CS0_N','CS1_N'});self.assertTrue(all(x[1]=='+3V3_DIGI' and x[5]=='GND' for x in d))
        adc,=pins('tranche','MCP3208');self.assertEqual([adc[n] for n in (1,2,3,4,5)],['MUX_COM','ADC_CH1','ADC_CH2','ADC_CH3','ADC_CH4'])
        self.assertEqual([round(.3*v+1.65,2) for v in (-5,0,5)],[.15,1.65,3.15]);self.assertEqual([5*(n*.0005)-5 for n in (0,2000,4000)],[-5,0,5])
    def test_looper(self):
        d,=pins('looper_rp2350','PCM1808PW');self.assertEqual([d[n] for n in (6,7,8,9,10,11,12)],['MCLK','LRCK','BCK','ADC_DOUT','MD0','MD1','FMT'])
        self.assertEqual(12_288_000//256,48000);self.assertEqual(48000*64,3_072_000)
    def test_boot_aux(self):
        s=(ROOT/'firmware/main/shift_bus.cpp').read_text();self.assertIn('aux_bits = hw::AUX_CVIO_CS0 | hw::AUX_CVIO_CS1;',s)
        a=(ROOT/'firmware/main/control_bus.cpp').read_text();self.assertIn('read_adc(uint8_t(c-7))',a);self.assertNotIn('analog::init();',a);self.assertIn('shift_bus::select_adc(-1);',a)
        self.assertNotIn('analog::set_cv', (ROOT/'firmware/main/audio.cpp').read_text())
        self.assertIn('filter.process(driven, cutoff, resonance, SR);', (ROOT/'firmware/main/audio.cpp').read_text())
    def test_schematic_no_endpoint_collisions(self):
        # Cross-check generated netlist against actual schematic pin coordinates and wire-label endpoints.
        for path in sorted((ROOT/'kicad').glob('*/*.kicad_sch')):
            board=path.parent.name;s=parse(path.read_text());libs={sval(x[1]):x for x in direct(direct(s,'lib_symbols')[0],'symbol')}
            expect={(r['Reference'],int(r['Pin'])):r['Net'] for r in rows(board,'nets')}
            def pt(x,y):return round(float(x),4),round(float(y),4)
            wire={}; labels={};nc=set();seen=set()
            for w in direct(s,'wire'):
                x,y=direct(w,'pts')[0][1:];a=pt(*x[1:]);b=pt(*y[1:]);self.assertNotIn(a,wire,(board,a));self.assertNotIn(b,wire,(board,b));wire[a]=b;wire[b]=a
            for n in direct(s,'label'):
                pos=pt(*direct(n,'at')[0][1:3]);self.assertNotIn(pos,labels,(board,pos));labels[pos]=sval(n[1])
            for n in direct(s,'no_connect'):nc.add(pt(*direct(n,'at')[0][1:3]))
            for sym in direct(s,'symbol'):
                ref=next(sval(a[2]) for a in direct(sym,'property') if sval(a[1])=='Reference');lib=libs[sval(direct(sym,'lib_id')[0][1])];x,y=pt(*direct(sym,'at')[0][1:3]);
                for unit in direct(lib,'symbol'):
                    for pin in direct(unit,'pin'):
                        num=int(sval(direct(pin,'number')[0][1]));px,py=pt(*direct(pin,'at')[0][1:3]);point=pt(x+px,y-py);self.assertNotIn(point,seen,(board,ref,num));seen.add(point)
                        net=expect[ref,num]
                        if net in ('','-'):self.assertIn(point,nc,(board,ref,num))
                        else:self.assertEqual(labels.get(wire.get(point)),net,(board,ref,num,point))
            self.assertEqual(len(seen),len(expect),(board,len(seen),len(expect)))
if __name__=='__main__':unittest.main(verbosity=2)
