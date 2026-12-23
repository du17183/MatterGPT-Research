"""Compile earlier generated pools and independently match pre-B3 proposals to receipts."""
from base import *
import zipfile
traces={};idents={};sig=Counter()
def mark(p):
 t=str(p.relative_to(E))
 if t not in traces:traces[t]=sha(p)
 return p
def fetch(p):return read(mark(p))
def ids():
 z=mark(Q/'data/jarvis-dft-3d-2021.zip');assert sha(z)=='03e5af365067117d97c73b83fc74b86f79cdba4cc592b346f5aa2209a24c3925'
 with zipfile.ZipFile(z)as f:
  return {x['jid']:(x['formation_energy_peratom'],x['optb88vdw_bandgap'],x['func'],*chem(x['atoms']['elements'])) for x in json.load(f.open(f.namelist()[0]))}
def run(pre,lab,arm,p,b,i,m,t):
 loc=p/'raw';stem=f'block-{b}'if p==Q else f'pilot-{b}-{arm}'
 name=stem+f'-{i:03d}';o=loc/stem/f'pool_{i:03d}';g=loc/(stem+'-generate')
 if p==Q:
  items=fetch(g/f'pool_{i:03d}.json')['requests'];dirs=[o];fold=o;h=t[m['structure_group']];sets=h['combinations']
 else:
  items=fetch(g/'proposal-ledger'/f'{i:03d}.json')['proposals'];dirs=[o,loc/(stem+'-complement')/f'pool_{i:03d}']
  fol=loc/'pool-audit'/name;fold=fol/'six';h=fetch(fol/'summary.json');sets=h['subsets']
 assert len(items)==6 and len(sets)==20 and h['target']==m['structure_group']
 tag=h['target'];ft=orig[tag];assert ft[0]==m['property']and ft[1]==m['gap']and ft[2]=='OptB88vdW',(tag,ft,m['property'],m['gap'])
 timing={};props={}
 for d in dirs:
  queue=fetch(d/'queue.json')
  for j,x in enumerate(queue):
   req=x.get('proposal_request_id',x['request_id']);idx,=[u for u,w in enumerate(items)if w['request_id']==req];rr=items[idx]
   assert x['slices']==rr['slices']and rr['target_id']==tag and rr['condition']['formation_energy_per_atom']==m['property']
   r=fetch(d/f'draw-{j:03d}'/'receipt.json');u=fetch(d/f'draw-{j:03d}.runtime.json')
   assert r['case']==x['request_id']and r['arm']=='b3'and u['returncode']==0
   sent=rr['native_parse']and rr['status']=='EOS'
   assert sent!=bool(r.get('skip'))
   if sent:assert sha256(rr['slices'].encode()).hexdigest()==r['input_sha256']
   assert idx not in timing;timing[idx]=u['end']-u['start']
  af=d/'evaluation/work/alignn/predictions.jsonl'
  if af.is_file():
   for line in mark(af).read_text().splitlines():
    a=json.loads(line);id0=a['identity'];k=fixhash(id0);idents[k]=id0;sig[k]+=1
    props[a['structure_sha256']]=a
 assert len(timing)==6
 if (fold/'pools.json').exists():
  f,=fetch(fold/'pools.json')
  assert f['target_id']==tag
  z=f['rows'];assert len(z)==6
  for j,y in enumerate(z):
   assert y['draw']==j and y['id']==items[j]['request_id'] and y['target']==m['property']and y['reference_gap']==m['gap']
   if y['valid']:
    pr=props[y['geom_sha']]
    assert pr['eform']==y['eform']and pr['gap']==y['gap']
    assert (abs(y['eform']-m['property'])<=.35)==y['eform_hit']and(abs(y['gap']-m['gap'])<=.50)==y['gap_hit']
    assert y['joint']==(y['eform_hit']and y['gap_hit'])
   else:assert not(y['joint']or y['eform_hit']or y['gap_hit'])
 else:
  assert all(x['frozen_empty_terminal']for x in sets)
  z=[dict(valid=False,eform=None,gap=None,eform_hit=False,gap_hit=False,joint=False,geom_sha=None,e3=None)for _ in items]
 comb={}
 for val in sets:
  ix=val['order'];k=sub(ix);assert not val['metric_errors']
  path=p/val['path'];out,=fetch(path/'pipeline_result.json')['pools'];assert out['target']==tag
  assert out['selected_unique']==val['d4_unique'] and out['unique_reasonable']==val['unique']
  if val['frozen_empty_terminal']:assert not any(val[x]for x in metric)
  else:
   t3,=fetch(path/'pools.json');u=t3['rows']
   assert [v['id'] for v in u]==[items[j]['request_id']for j in ix]
   assert [v['geom_sha']for v in u]==[z[j]['geom_sha']for j in ix]
   assert len({v['e3']for v in u if v['valid']and v['joint']})==val['joint_unique']
   assert len({v['e3']for v in u if v['valid']})==val['unique']
   for c,field in [('valid','reasonable'),('gap_hit','gap_hit'),('eform_hit','eform_hit')]:
    assert sum(int(z[j][c])for j in ix)==val[field]==sum(y[c]for y in u)
  sec=sum(timing[j]for j in ix)
  if p==Q:assert abs(sec-val['b3_service_s_sum'])<1.e-8
  assert k not in comb
  comb[k]=dict(order=ix,s=sec,y=[val[x]for x in metric])
 seed=items[0]['sampling_seed']
 assert all(r['sampling_seed']==seed for r in items)
 pre.append(dict(name=name,domain='q' if p==Q else 'pilot',block=b,target=tag,seed=seed,weights=items[0]['seed'],ef=m['property'],gap=m['gap'],phase=m['phase'],el=ft[4],
     samples=[{k:r[k]for k in ('slices','native_parse','status','draw','request_id','tape_sha')}for r in items]))
 lab[name]=dict(a5=sub(h['selected']['A5']['order']) if p==Q else None,formula=ft[3],comb=comb,proxy=[{k:v[k]for k in ('valid','eform','gap','eform_hit','gap_hit','joint','e3','geom_sha')}for v in z])
if __name__=='__main__':
 orig=ids();pre=[];lab={}
 a=mark(Q/'raw/oracle-audit.json');assert sha(a)=='1cbddd286736994a7d78f2a733c5009292847c259bc73ca76238fec424ca85d2'
 t={r['target']:r for r in read(a)['targets']}
 for p,blocks,arms in [(Q,'abcdefgh',('q',)),(S,'abc',('g0','g1','g3'))]:
  for b,arm in product(blocks,arms):
   for i,m in enumerate(fetch(p/'config'/f'roster-{b}.json')):run(pre,lab,arm,p,b,i,m,t)
   print(p.name,b,arm,len(pre),flush=True)
 assert len(idents)==1 and len(pre)==136
 reserve={x['structure_group']: '-'.join(sorted(x['composition'].split()))for b in 'defghi'for x in fetch(S/'config'/f'roster-{b}.json')}
 assert len(reserve)==48 and not set(reserve)&{x['target']for x in pre}
 save(A/'reserved_elements.json',sorted(set(reserve.values())))
 save(A/'pre.json',pre);save(A/'outcomes.json',lab);save(A/'alignn.json',idents)
 save(C/'input_hashes.json',traces)
 print(sig,len(traces),'verified inputs')
