"""Audit receipts, reference events, saved E3 results and both serialized structures."""
import csv,hashlib,json
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parents[1]
def rows(name):return list(csv.DictReader((root/'results'/name).open()))
events=rows('new_state.csv');pairs=rows('new_match.csv')
assert len(events)==144 and len(pairs)==72
assert all(all(q[c]=='1' for c in 'physical fg denied states objective_sha x_end final_grad f_sha task warn nit'.split()) for q in events)
assert all(q['match']==q['byte']=='1' and q['asym']=='0' for q in pairs)
q=rows('new_perturb.csv')
assert len(q)==12 and sum(int(v['perturb']) for v in q)==16884 and sum(int(v['fg']) for v in q)==430
assert all(x['perturb_ok']==x['perturb'] and x['fg_ok']==x['fg'] for x in q)
expected={(r['id'],r['protocol'],r['arm'],int(r['rep'])):r for r in rows('quality.csv') if r['source']=='new'}
assert len(expected)==144
codes=Counter()
for p in (root/'raw/trial').glob('*/receipt.json'):
 j=json.loads(p.read_text())
 key=(j['id'],j['protocol'],j['arm'],j['rep'])
 r=expected.pop(key);assert r['valid']=='1'
 for suf,col in [('json','structure_hash'),('cif','cif_hash')]:
  data=p.parent/'structures'/('0000.'+suf)
  assert hashlib.sha256(data.read_bytes()).hexdigest()==r[col]
 codes[(key[0],r['structure_hash'],r['cif_hash'])]+=1
assert not expected and len(codes)==12 and set(codes.values())=={12}
print('144/144 ledger comparisons, 72/72 pairs, 12 x 12 identical JSON and CIF digests across arms and protocols.')
