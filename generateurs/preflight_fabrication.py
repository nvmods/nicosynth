#!/usr/bin/env python3
"""Le contrôle de release est volontairement bloquant tant que la RC1 est en qualification."""
from pathlib import Path
import shutil, subprocess, sys
ROOT=Path(__file__).resolve().parents[1]
reports=ROOT/'rapports'/'erc_natif';reports.mkdir(parents=True,exist_ok=True)
cli=shutil.which('kicad-cli')
if not cli:
    print('BLOQUANT: kicad-cli absent. Installer KiCad 9 et relancer ce script.');sys.exit(2)
failed=[]
for sch in sorted((ROOT/'kicad').glob('*/*.kicad_sch')):
    if sch.parent.name=='carte_analogique':continue # bypass cable, no PCB
    r=subprocess.run([cli,'sch','erc','--exit-code-violations','-o',str(reports/(sch.stem+'.rpt')),str(sch)])
    if r.returncode:failed.append(sch.stem)
print('ERC en échec:',failed)
if not list((ROOT/'kicad').glob('*/*.kicad_pcb')):print('BLOQUANT: aucun PCB routé; DRC impossible.')
print('BLOQUANT: SSI2164, protection patch/CV, références mécaniques, tests cibles et mesures restent ouverts. RC1 jamais auto-approuvée.')
sys.exit(1)
