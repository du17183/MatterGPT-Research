"""Cold loader comparison roster; no reuse of formal or prior development compositions."""
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'innovation2-cross-wave1/src'))
import seal_live

seal_live.ROOT=root
seal_live.RNG=49015119
seal_live.BLOCKS=('dev-a','dev-b','dev-c')
seal_live.main()
