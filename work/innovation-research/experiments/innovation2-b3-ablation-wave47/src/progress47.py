from pathlib import Path
from collections import Counter
import json,time
root=Path(__file__).resolve().parents[1]/'raw'
rows=[]
for a in 'LR':
    q=[]
    for f in (root/a).glob('*/receipt.json'):
        try:q.append(json.loads(f.read_bytes()))
        except Exception:pass
    if not q:continue
    rows+=q
    print(a,len(q),'of 1008',len(set(r['id'] for r in q)), 'cases seen. elapsed',int(time.time()-json.loads((root/a/'boot.json').read_bytes())['stamp']))
print(len(rows),Counter(r['result']['status'] for r in rows),'bad',sum(not(r['clean'] and r['gc'] and len(r['stage2'])==1 and r['stage2'][0]['same']) for r in rows),'overspend',sum(r['protocol']=='hard' and any(t['physical']>15000 for t in r['stage2']) for r in rows))
