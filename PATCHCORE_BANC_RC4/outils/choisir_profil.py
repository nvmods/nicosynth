#!/usr/bin/env python3
"""Configure le firmware de banc à deux tranches. Aucun flash automatique."""
import argparse
from pathlib import Path
roles='VCO1 VCO2 VCF ENV LFO MIX VCA SEQA SEQB FX RND DRUM RHYTHM LOOP CVIO UTIL'.split()
profiles=[('VCO1','MIX'),('LFO','VCF'),('ENV','VCA'),('SEQA','SEQB'),('DRUM','RHYTHM'),('CVIO','UTIL'),('LOOP','FX'),('VCO2','RND')]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('a',choices=roles,nargs='?');p.add_argument('b',choices=roles,nargs='?')
p.add_argument('--usb-valide',action='store_true',help='Seulement après validation limiteur matériel, câblage et simulation OC, voir recette.')
p.add_argument('--liste',action='store_true');args=p.parse_args()
if args.liste:
 for a,b in profiles:print(a,b)
 raise SystemExit(0)
if not args.a or not args.b or args.a==args.b:p.error('Choisir deux rôles distincts ou --liste')
f=Path(__file__).resolve().parents[1]/'firmware_banc/main/bench_selection.h'
f.write_text('#pragma once\n#define BENCH_ROLE_A %d\n#define BENCH_ROLE_B %d\n#define BENCH_USB_ARMED %d\n'%(roles.index(args.a),roles.index(args.b),int(args.usb_valide)))
print('A =',args.a,'; B =',args.b,'; USB =',args.usb_valide)
print('Recompiler firmware_banc, ne jamais utiliser firmware machine avec deux tranches.')
