from pathlib import Path
import random,json,hashlib
W=Path(__file__).resolve().parents[1]
rng=random.Random(450237)
blocks=[[],[]]
for i in (0,16,32):
    ids=list(range(i,i+16));rng.shuffle(ids)
    for j in (0,1):blocks[j].extend(ids[8*j:8*j+8])
for b in blocks:rng.shuffle(b)
cfg=dict(blocks=blocks,seed=450237,sequence=['A1 0','A5 0','A5 1','A1 1'],purpose='Secondary paired sensitivity with no interleaved forced collections, startup included. Same 48 inputs; no new independent cases. Not pooled with primary. Planned during primary, before secondary runs.',
         sources={f:hashlib.sha256((W/'src'/f).read_bytes()).hexdigest() for f in ['blocks45.sh','blockplan45.py','isolated45.py','budget45.py']})
with (W/'config/block45.json').open('x') as f:json.dump(cfg,f,indent=2)
