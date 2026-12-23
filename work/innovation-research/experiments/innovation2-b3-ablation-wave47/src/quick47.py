from pathlib import Path
import json
raw=Path(__file__).resolve().parents[1]/'raw'
jobs=[json.loads(p.read_bytes()) for p in raw.glob('[LR]/*/receipt.json')]
assert len(jobs)==2016
refs=json.loads((raw.parent.parent/'innovation2-b3-confirmation-wave46/raw/serial/summary.json').read_bytes())
for p in ('native','hard'):
 print(p,'wall cpu solver exact cif')
 seq={(z['arm'],z['i']):z for z in jobs if z['protocol']==p}
 for a in 'W N T G GR R B M D X Y Z'.split():
    g=[seq[a,i] for i in range(84)]
    print(a,round(sum(r['wall_s'] for r in g),3),round(sum(r['core_s'] for r in g),3),round(sum(r['stage2'][0]['solver_s'] for r in g),3),sum(r['stage2'][0]['states']==refs[r['i']][p]['states'] for r in g),sum(r['result']['cif_sha256']==seq['W',r['i']]['result']['cif_sha256'] for r in g))
