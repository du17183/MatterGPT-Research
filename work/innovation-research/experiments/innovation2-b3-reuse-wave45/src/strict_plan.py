from pathlib import Path
import json,hashlib,random
w=Path(__file__).resolve().parents[1]
rng=random.Random(450512)
ix=list(range(48));rng.shuffle(ix)
tasks=[]
for i in range(0,48,4):
    arms=['A1','A2','A3','A5'];rng.shuffle(arms)
    positions=list(range(4));rng.shuffle(positions)
    for j,offset in enumerate(positions):
        tasks.extend(dict(index=ix[i+j],arm=a) for a in arms[offset:]+arms[:offset])
with (w/'config/strict-p96.json').open('x') as f:json.dump(dict(order=tasks,seed=450512,source=hashlib.sha256((w/'src/strict_p96.py').read_bytes()).hexdigest(),
   scope='Supplementary single pass per arm, planned after native and edge diagnostics. Same 48 inputs. Hard 15000. Complete P96 and CPU. Do not pool with primary; check endpoint and state, report timings as sensitivity only.'),f,indent=2)
