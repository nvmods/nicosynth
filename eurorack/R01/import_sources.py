#!/usr/bin/env python3
"""Import conservateur de sources publiques. Aucun routage, aucune ecriture dans le depot NicoSynth."""
from pathlib import Path
import argparse, csv, json, shutil, subprocess, zipfile, re, sys, os

REPOS={
 'erica_legacy':'https://github.com/erica-synths/diy-eurorack.git',
 'hagiwo_mod1':'https://github.com/modulove/MOD1.git',
 'europi':'https://github.com/Allen-Synthesis/EuroPi.git',
 'hagiwo_vdco':'https://github.com/Metamorphart/HAGIWO-Arduino-VDCO.git',
 'hagiwo_cats':'https://github.com/mzuelch/CATs-Eurosynth.git',
 'hagiwo_vco_smd':'https://github.com/crowselectromusic/HagiwoVCO.git',
}
# Last three are community adaptations, not the original HAGIWO schematics.
BOARD_EXT={'.kicad_pcb','.brd','.gbr','.drl','.ger','.gerber','.gtl','.gbl','.gts','.gbs','.gto','.gbo','.gko','.gml','.gm1','.g2','.g3','.pos','.ses','.dsn'}
EXCLUDED={'.git','__pycache__','.github','node_modules'}

def run(cmd,**kw): return subprocess.run([str(c) for c in cmd],check=True,text=True,**kw)
def cli_path(explicit=None):
 if explicit: return str(Path(explicit).resolve())
 path=shutil.which('kicad-cli')
 if path:return path
 if os.name=='nt':
  base=Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'KiCad'
  if base.exists():
   candidates=sorted(base.glob('*/bin/kicad-cli.exe'),reverse=True)
   if candidates:return str(candidates[0])
 return None

def unpack_zip(path,dst):
 dst.mkdir(parents=True,exist_ok=False)
 with zipfile.ZipFile(path) as z:
  for info in z.infolist():
   name=info.filename.replace('\\','/')
   rel=Path(name)
   if rel.is_absolute() or '..' in rel.parts or ':' in name or (info.external_attr>>16)&0o170000==0o120000:
    raise ValueError(f'Entree ZIP dangereuse : {name}')
   target=dst/rel
   if info.is_dir():target.mkdir(parents=True,exist_ok=True)
   else:
    target.parent.mkdir(parents=True,exist_ok=True)
    with z.open(info) as inp,target.open('wb') as out:shutil.copyfileobj(inp,out)

def ignored(folder,names):
 return [n for n in names if n in EXCLUDED or Path(n).suffix.lower() in BOARD_EXT or n.endswith('-backups') or n.endswith('.zip')]

def native(path):
 try: return path.open('rb').read(512).lstrip().startswith((b'(kicad_sch',b'EESchema Schematic File Version'))
 except OSError:return False

def collect(src,dst,cli,upgrade,erc):
 shutil.copytree(src,dst,ignore=ignored,symlinks=False)
 items=[]
 for sch in sorted(dst.rglob('*')):
  if sch.suffix.lower() not in {'.sch','.kicad_sch'} or not sch.is_file():continue
  rel=str(sch.relative_to(dst))
  if not native(sch):items.append([rel,'NON_KICAD','Import manuel EAGLE si applicable']);continue
  if sch.suffix.lower()=='.sch':
   if not upgrade or not cli:items.append([rel,'LEGACY','Ouvrir et enregistrer dans KiCad']);continue
   try:
    run([cli,'sch','upgrade',sch]);new=sch.with_suffix('.kicad_sch')
    if not new.exists():raise RuntimeError('Fichier converti absent')
    sch=new
   except (subprocess.CalledProcessError,RuntimeError,OSError) as exc:items.append([rel,'ECHEC_UPGRADE',str(exc)]);continue
  status='NATIF_NON_QUALIFIE';message='Verifier symboles, empreintes et compatibilite electrique'
  if erc and cli:
   report=sch.with_suffix('.erc.txt')
   try:run([cli,'sch','erc','--exit-code-violations','--output',report,sch]);status='ERC_OK_NON_QUALIFIE';message='ERC seul, pas de validation electrique ou de fabrication'
   except (subprocess.CalledProcessError,OSError) as exc:status='ERC_A_REVOIR';message=str(exc)
  items.append([str(sch.relative_to(dst)),status,message])
 for p in sorted(dst.rglob('*.pdf')):items.append([str(p.relative_to(dst)),'PDF_REFERENCE','Pas de conversion automatique PDF vers circuit'])
 return items

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--destination',default=str(Path(__file__).parent/'sources_importees'))
 p.add_argument('--repo',choices=REPOS,action='append',help='Par defaut tous les depots listes')
 p.add_argument('--archive',type=Path,action='append',default=[],help='ZIP deja recupere, conserve intact; peut etre repete')
 p.add_argument('--local-only',action='store_true',help='Ne pas contacter GitHub; traiter uniquement --archive')
 p.add_argument('--kicad-cli');p.add_argument('--upgrade',action='store_true');p.add_argument('--erc',action='store_true')
 a=p.parse_args();base=Path(a.destination).resolve();base.mkdir(parents=True,exist_ok=False)
 refs=base/'references';refs.mkdir();work=base/'schemas_a_router';work.mkdir();extracted=base/'archives_extraites';extracted.mkdir()
 cli=cli_path(a.kicad_cli);rows=[];provenance=[];fail=0
 if (a.upgrade or a.erc) and not cli:print('KiCad CLI non trouve : conversion/ERC non executes.',file=sys.stderr)
 def handle(name,src,url,commit):
  nonlocal fail
  provenance.append(dict(nom=name,url=url,commit=commit))
  # expand embedded archives individually; retain the originals in refs
  for i,z in enumerate(sorted(src.rglob('*.zip'))):
   try:
    ext=extracted/f'{name}_{i:03d}_{z.stem}';unpack_zip(z,ext)
    # retain upstream license context along with the unpacked module
    for lic in src.iterdir():
     if lic.is_file() and (lic.name.lower().startswith(('license','licence','copying')) or lic.name.lower()=='readme.md'):
      target=ext/('UPSTREAM_'+lic.name)
      if not target.exists():shutil.copy2(lic,target)
    rows.extend([[name+' / '+z.stem,*r] for r in collect(ext,work/ext.name,cli,a.upgrade,a.erc)])
   except Exception as e:fail+=1;rows.append([name,str(z),'ECHEC_ARCHIVE',str(e)])
  rows.extend([[name,*r] for r in collect(src,work/name,cli,a.upgrade,a.erc)])
 for name in ([] if a.local_only else (a.repo or list(REPOS))):
  url=REPOS[name];src=refs/name
  try:
   run(['git','clone','--depth','1','--',url,src]);commit=run(['git','-C',src,'rev-parse','HEAD'],capture_output=True).stdout.strip();handle(name,src,url,commit)
  except Exception as e:fail+=1;rows.append([name,'','ECHEC_IMPORT',str(e)])
 for i,arc in enumerate(a.archive):
  name=f'local_{i:03d}_{arc.stem}';src=refs/name
  try:unpack_zip(arc.resolve(),src);handle(name,src,str(arc.resolve()),None)
  except Exception as e:fail+=1;rows.append([name,'','ECHEC_IMPORT',str(e)])
 (base/'PROVENANCE.json').write_text(json.dumps(provenance,indent=2,ensure_ascii=False),encoding='utf-8')
 with (base/'INVENTAIRE.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f,delimiter=';');w.writerow(['Source','Fichier','Etat','Notes']);w.writerows(rows)
 print(f'{len(rows)} fichiers inventories; {fail} erreurs. Dossier : {base}')
 return 1 if fail else 0
if __name__=='__main__':sys.exit(main())
