"""Seal mechanism cohorts and blind formal rosters using the frozen data preparation."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'innovation2-cross-wave1/src'))
import seal_live

seal_live.ROOT=ROOT
seal_live.RNG=451260411
seal_live.BLOCKS=tuple(f'{phase}-{letter}' for phase in ('dev','formal') for letter in 'abcdef')
seal_live.main()
path=ROOT/'config/live-seal.json'
data=json.loads(path.read_bytes())
assert len(data['rosters'])==12
for k,(name,block) in enumerate(data['rosters'].items()):
    if name.startswith('dev'):
        block['seeds']=[1206410173+104729*k+8191*j for j in range(3)]
    else:
        block['seed']=1206470731+11041*k
path.write_text(json.dumps(data,indent=2)+'\n')
for name,rec in data['rosters'].items():
    assert rec['sha256']==sha256((ROOT/f'config/roster-{name}.json').read_bytes()).hexdigest()
