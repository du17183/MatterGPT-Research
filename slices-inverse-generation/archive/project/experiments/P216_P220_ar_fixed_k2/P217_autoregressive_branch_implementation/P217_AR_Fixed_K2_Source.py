"""Phase-local entry invoking the shared P216–P220 candidate-bank runner."""
import runpy
import sys
from pathlib import Path

if __name__ == "__main__":
    source = Path(__file__).resolve().parents[1] / "src"
    sys.path.insert(0, str(source))
    runpy.run_path(str(source / "pilot.py"), run_name="__main__")
