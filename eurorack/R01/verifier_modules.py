from pathlib import Path
import subprocess,sys
from import_sources import cli_path
cli=cli_path(sys.argv[1] if len(sys.argv)>1 else None)
if not cli:sys.exit('KiCad CLI non trouve. Passer le chemin de kicad-cli.exe en argument.')
root=Path(__file__).parent;rc=0
for sch in sorted((root/'modules_nicosynth').rglob('*.kicad_sch')):
 print('\n'+sch.name,flush=True)
 for args in [['sch','erc','--exit-code-violations','--output',sch.with_suffix('.erc.txt'),sch],['sch','export','netlist','--output',sch.with_suffix('.net'),sch],['sch','export','pdf','--output',sch.with_suffix('.pdf'),sch]]:
  r=subprocess.run([cli,*map(str,args)]);rc|=bool(r.returncode)
sys.exit(rc)
