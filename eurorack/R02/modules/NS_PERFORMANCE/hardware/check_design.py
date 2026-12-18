#!/usr/bin/env python3
"""Check exact connected pins in CSV, Eeschema XML netlist and PCB.
Run with system Python (pcbnew) + kicad-cli installed. Doesn't qualify circuits or PCB routing.
"""
import csv, subprocess, tempfile, xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew
base=Path(__file__).resolve().parent
def check(kind):
    name='NS_PERFORMANCE_'+kind
    with tempfile.TemporaryDirectory() as t:
        xml=Path(t)/'nets.xml'
        subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(xml),str(base/(name+'.kicad_sch'))],check=True)
        rows=list(csv.DictReader((base/(name+'_netmap.csv')).open()))
        expected={(r['Ref'],r['Pin']):r['Net'] for r in rows if r['Net']!='NC'}
        actual={(node.attrib['ref'],node.attrib['pin']):net.attrib['name'].lstrip('/') for net in ET.parse(xml).findall('.//nets/net') for node in net.findall('node') if not net.attrib['name'].startswith('unconnected-')}
        assert actual==expected,(kind,'schematic',expected.items()-actual.items(),actual.items()-expected.items())
        b=pcbnew.LoadBoard(str(base/(name+'.kicad_pcb')))
        pcb={(f.GetReference(),p.GetNumber()):p.GetNetname().lstrip('/') for f in b.GetFootprints() for p in f.Pads() if p.GetNetname()}
        assert pcb==expected,(kind,'PCB',expected.items()-pcb.items(),pcb.items()-expected.items())
        print(f'{kind}: {len(expected)} pins connectés identiques CSV / SCH / PCB')
        return b
m,f=check('main'),check('front')
def pads(board,ref):return { (p.GetPosition().x,p.GetPosition().y):p.GetNetname() for fp in board.GetFootprints() if fp.GetReference()==ref for p in fp.Pads()}
assert pads(m,'J3')==pads(f,'J101'),'Stack connector: positions/nets do not match'
print('32 broches de raccordement façade / carte principale: positions et nets identiques.')
print('Aucun contrôle de routage, d’implantation mécanique et de comportement électrique.')
