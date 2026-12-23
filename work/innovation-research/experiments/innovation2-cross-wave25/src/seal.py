"""Exclude all previous cohorts, then seal new development and confirmation rosters."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'innovation2-cross-wave1/src'))
import seal_live

seal_live.ROOT=ROOT
seal_live.RNG=2525612369
seal_live.main()
ledger=ROOT/'config/live-seal.json'
data=json.loads(ledger.read_bytes())
assert len(data['rosters'])==9
for index, block in enumerate(data['rosters'].values()):
    block['seed']=1601877621+811*index
ledger.write_text(json.dumps(data,indent=2)+'\n')
