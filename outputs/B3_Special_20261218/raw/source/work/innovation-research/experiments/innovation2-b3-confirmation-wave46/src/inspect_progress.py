from pathlib import Path
from collections import Counter
import json,time
W=Path(__file__).resolve().parents[1]
rows=[]
for lane in ['L','R']:
    if not (W/'raw'/lane/'boot.json').exists():continue
    start=json.loads((W/'raw'/lane/'boot.json').read_bytes())['time']
    data=[]
    for f in (W/'raw'/lane).glob('*/receipt.json'):
        try:r=json.loads(f.read_bytes())
        except Exception:continue
        data.append(r)
    dt=time.time()-start
    print(lane,len(data),'of 1008',round(dt,1),'s','projected remaining',round((1008-len(data))*dt/max(1,len(data)),1))
    rows+=data
print('completed',len(rows),dict(Counter(x['status'] for x in rows)),dict(Counter(x['protocol'] for x in rows)))
print('unsealed/unclean',sum(not(v['clean'] and v['gc_enabled'] and len(v['stage2'])==1 and v['stage2'][0]['same_seal']) for v in rows))
print('hard overspend',sum(v['protocol']=='hard' and v['stage2'] and v['stage2'][0]['physical']>15000 for v in rows))
print('hard reached cases',sorted({v['id'] for v in rows if v['protocol']=='hard' and v['stage2'] and v['stage2'][0]['denied']}))
