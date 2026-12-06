#!/usr/bin/env python3
"""ERC/DRC natifs, après remplissage manuel des zones dans KiCad. Jamais de release auto."""
from pathlib import Path
import shutil, subprocess, sys
root=Path(__file__).resolve().parents[1]
reports=root/'rapports'/'controle_kicad_rc2';reports.mkdir(parents=True,exist_ok=True)
cli=shutil.which('kicad-cli')
if not cli:
    print('BLOQUANT : kicad-cli absent ; installer KiCad 9.');sys.exit(2)
failed=[];missing=[]
for sch in sorted((root/'kicad').glob('*/*.kicad_sch')):
    for kind,action,p in [('sch','erc',sch),('pcb','drc',sch.with_suffix('.kicad_pcb'))]:
        if not p.exists():missing.append(p.stem);continue
        r=subprocess.run([cli,kind,action,'--exit-code-violations','-o',str(reports/(p.stem+'_'+action+'.rpt')),str(p)])
        if r.returncode:failed.append((p.stem,action,r.returncode))
print('PCB manquants:',missing,'; ERC/DRC non conformes:',failed)
print('NON LIBERE : validation des empreintes, remplissage des zones, mesures et validation humaine obligatoires.')
sys.exit(1)
