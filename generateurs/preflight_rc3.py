#!/usr/bin/env python3
"""KiCad 9: reports only. Explicit signed, per-file approval required for export.
No signature means no manufacturing output, even if ERC/DRC pass.
"""
from pathlib import Path
import sys,os,shutil,subprocess,argparse,hashlib,json
R=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--board',action='append');ap.add_argument('--cli');ap.add_argument('--export',action='store_true');args=ap.parse_args()
cli=args.cli or shutil.which('kicad-cli') or next((str(p) for p in (Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'KiCad').glob('*/bin/kicad-cli.exe')),None)
if not cli:print('BLOQUANT : KiCad CLI absent. Installer KiCad 9 et relancer.');sys.exit(2)
print(subprocess.check_output([cli,'version'],text=True))
reports=R/'rapports'/'controle_natif_rc3';reports.mkdir(parents=True,exist_ok=True)
boards=sorted((R/'kicad').glob('*/*.kicad_sch'));boards=[p for p in boards if not args.board or p.stem in args.board]
if not boards or (args.board and set(args.board)!={p.stem for p in boards}):sys.exit('Carte inconnue')
checks={};approved={};approval_file=R/'docs'/'APPROBATIONS_FABRICATION_RC3.json'
if approval_file.exists():approved=json.loads(approval_file.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for sch in boards:
 name=sch.stem;pcb=sch.with_suffix('.kicad_pcb');print(name,flush=True)
 if not pcb.exists():checks[name]={'missing':True};continue
 erc=subprocess.run([cli,'sch','erc','--exit-code-violations','-o',str(reports/(name+'_erc.rpt')),str(sch)]).returncode
 drc=subprocess.run([cli,'pcb','drc','--schematic-parity','--exit-code-violations','-o',str(reports/(name+'_drc.rpt')),str(pcb)]).returncode
 a=approved.get(name,{})
 signoff=bool(a.get('validateur') and a.get('date') and all(a.get(k) is True for k in ('empreintes','mecanique','alimentation','zones_remplies','signaux','revue_electrique')) and a.get('sha256_pcb')==sha(pcb) and a.get('sha256_sch')==sha(sch))
 checks[name]={'erc':erc,'drc':drc,'approbation':signoff,'sha256_pcb':sha(pcb),'sha256_sch':sha(sch)}
(reports/'resultats.json').write_text(json.dumps(checks,indent=2))
blocked=[n for n,c in checks.items() if c.get('erc')!=0 or c.get('drc')!=0 or not c.get('approbation')]
if blocked:print('NON LIBERE :',', '.join(blocked));sys.exit(1)
if args.export:
 for sch in boards:
  pcb=sch.with_suffix('.kicad_pcb');out=R/'fabrication_validateur' / sch.stem;out.mkdir(parents=True,exist_ok=True)
  for fmt in ('gerbers','drill'):
   subprocess.run([cli,'pcb','export',fmt,'-o',str(out)+os.sep,str(pcb)],check=True)
 print('Exports à vérifier dans le visualiseur Gerber avant commande.')
else:print('Contrôles et approbations OK. Ajouter --export pour exporter.')
