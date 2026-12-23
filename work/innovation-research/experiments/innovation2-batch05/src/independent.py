"""Cross-check release artifacts without a model forward or a fresh reconstruction."""
from assess import *
from c2check import c2, Graph
from collections import Counter
from pathlib import Path
from hashlib import sha256
def digest(p):return sha256(p.read_bytes()).hexdigest()
def main():
 stats={};counts=Counter()
 for n in ['six','mle']+[k for k in names if k not in ['I15','I16','I17']]:
  hits=Counter()
  for q in ('screen','screen2'):
   for i in range(8):
    p=read(A/q/n/f'proposal-ledger/{i:03d}.json')
    assert len(p['proposals'])==6 and len(set(p['selected']))==3
    graphs=[]
    for v in p['proposals']:
     hits['draws']+=1;hits[v['status']]+=1
     if v['status']=='EOS':assert c2(v['slices'],True)
     if v['native_parse']:graphs.append(Graph.parse(v['slices']).quotient())
    hits['quotient_duplicate']+=len(graphs)-len(set(graphs))
  stats[n]=hits
 for key,arms in read(A/'blocks.json').items():
  group,k=key.split(':')
  for n,t in arms.items():
   p=root(group,k,n)
   times=[];uq=0
   for i in range(8):
    u=p/f'pool_{i:03d}'
    if (u/'pipeline_result.json').exists():
     end=read(u/'pipeline_result.json')['pools'][0]
     ids=end['selected_ids']
     unique={z['e3'] for z in read(u/'pools.json')[0]['rows'] if z['valid'] and z['id'] in ids}
     times.append(end['delivered']);uq+=len(unique)
    for q in range(3):
     d=u/f'draw-{q:03d}'
     if not (d/'receipt.json').exists():
      assert read(u/f'draw-{q:03d}.runtime.json').get('outcome')=='GENERATION_FILTER' and not read(u/'queue.json')[q]['native_parse']
      counts['charged_without_B3']+=1;continue
     r=read(d/'receipt.json')
     assert r['arm']=='b3'
     counts['receipts']+=1
     h=r['result'].get('cif_sha256')
     if h:
      f,=list((d/'p96/structures').glob('*.cif'))
      assert digest(f)==h
      counts['cif_bytes']+=1
   assert uq==t['unique'] and abs(max(times)-read(p/'runtime.json')['start']-t['seconds'])<1e-8
   counts['runs']+=1
 assert digest(A/'frozen.pt')==read(A/'features.json')['sha']
 save(A/'independent.json',dict(counts=counts,screens=stats))
 print(counts,stats['six'],stats['I10'],stats['I20'])
if __name__=='__main__':main()
