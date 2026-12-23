"""Select three genuinely fresh development groups for the atom-declaration experiment."""
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'innovation2-cross-wave1/src'))
import seal_live

seal_live.ROOT=root
seal_live.RNG=20429126
seal_live.BLOCKS=('dev-a','dev-b','dev-c')
seal_live.main()
