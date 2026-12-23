"""Reuse the frozen JARVIS encoding with a fresh, composition-disjoint roster."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "innovation2-r3/src"))
import seal_external

seal_external.WAVE = HERE.parents[1]
seal_external.LAYOUT = {name: [3, 6, 3] for name in ("a","b","c","d","e","f")}

if __name__ == "__main__":
    seal_external.main()
