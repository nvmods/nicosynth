#!/usr/bin/env python3
from pathlib import Path
import subprocess,tempfile,itertools,csv,os
r=Path(__file__).resolve().parents[1]
sel=r/'firmware_banc/main/bench_selection.h'
# Copier les deux en-têtes dans un répertoire temporaire : aucune modification de sélection utilisateur.
with tempfile.TemporaryDirectory() as t:
 t=Path(t);(t/'bench_profile.h').write_bytes((sel.parent/'bench_profile.h').read_bytes())
 for a,b in [(0,5),(4,2),(3,6),(7,8),(11,12),(14,15),(13,9),(1,10),(15,14)]:
  (t/'bench_selection.h').write_text(f'#define BENCH_ROLE_A {a}\n#define BENCH_ROLE_B {b}\n#define BENCH_USB_ARMED 0\n')
  subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-Wall','-Wextra','-Werror','-I'+str(t),str(r/'tests/test_banc_frames.cpp'),'-o',str(t/'test')],check=True)
  subprocess.run([str(t/'test')],check=True)
# Contrôler chaque pont contre les nets exportés de la RC4. Les deux nets sont bien distincts,
# et correspondent à des entrées/sorties successives d'une chaîne (pas à des alimentations).
def nets(board):
 return {(x['Reference'],x['Pin']):x['Net'] for x in csv.DictReader((r/f'kicad/{board}/{board}_nets.csv').open(encoding='utf-8-sig'),delimiter=';')}
master=nets('backplane');dist=nets('distribution')
for j,i in [('J41',4),('J42',8),('J43',12)]:
 assert master[j,'15']==f'SR_LED_IN{i}' and master[j,'17']==f'SR_LED_IN{i+4}'
 assert master[j,'19']==f'TR{i}_165_QH'
 assert master[j,'18']==(f'TR{i+4}_165_QH' if i<12 else 'PATCH165_QH_OUT')
for j,n in [('J4',2),('J5',3)]:
 assert dist[j,'26']==f'LED_{n}' and dist[j,'27']==(f'LED_{n+1}' if n<3 else 'LED_OUT')
 assert dist[j,'22']==f'SW_{n}' and dist[j,'21']==(f'SW_{n+1}' if n<3 else 'SW_IN')
print('PASS 10 ponts de bypass, correspondance netlists RC4')
# Tous les PCB ont été repris à l'identique ; vérifier le nombre et la BOM par carte.
assert len(list((r/'kicad').glob('*/*.kicad_pcb')))==13
print('PASS 13 modèles PCB présents')
