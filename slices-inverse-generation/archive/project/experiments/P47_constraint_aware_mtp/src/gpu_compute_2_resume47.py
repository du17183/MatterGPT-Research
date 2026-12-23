from pathlib import Path
from runpy import run_path
_module=run_path(str(Path(__file__).with_name("gpu_compute-2_resume47.py")))
snapshot=_module["snapshot"]
start_ticks=_module["start_ticks"]
