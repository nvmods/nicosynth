from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parent / "jumeau_numerique" / "lancer_local.py"), run_name="__main__")
