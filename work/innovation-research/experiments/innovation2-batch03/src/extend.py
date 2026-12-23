from pathlib import Path
import json,csv
B=Path(__file__).resolve().parents[1]; E=B.parent
q=B/'history/proposals.csv'
rows=list(csv.DictReader(q.open()))
rows=[r for r in rows if not 31<=int(r['wave'][1:])<=36]
for j in range(31,37):
 p=next((E/f'innovation2-cross-wave{j}/raw').glob('*-50.json'))
 d=json.loads(p.read_bytes())
 for n,v in d.get('policies',d.get('variants')).items():
  rows.append(dict(wave=f'W{j}',line=n+' '+json.dumps(v,ensure_ascii=False),path=str(p.relative_to(E))))
assert len(rows)==1950
with q.open('w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(sorted(rows,key=lambda r:r['wave']))

