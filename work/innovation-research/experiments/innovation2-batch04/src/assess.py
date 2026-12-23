from pathlib import Path
import sys,json,hashlib,csv,statistics as st,math,random
B=Path(__file__).resolve().parents[1];E=B.parent;A=B/'raw'
sys.path.insert(0,str(E/'innovation2-cross-wave37/src'))
from audit_live import reference as ref
read=ref.read
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=1,allow_nan=False)+'\n')
def rosters():return read(B/'config/live-seal.json')['rosters']
names=[f'I{k:02d}' for k in range(1,21)]
def screen():
 scr=A/'screen';out={}
 for n in ['six','mle']+names:
  d=read(A/f'{n}-cuda.json') if n!='six' else {}
  if 'cal' in d:
   c=d['cal'];out[n]=dict(admit=c['brier']<c['reference'] and c['balanced']>.6 and c['tp']>=.7*c['pos'],cal=c,blind=d['blind'])
   continue
  p=scr/n
  if not (p/'results.json').exists():continue
  scrd=read(p/'results.json');m=scrd['measurements']
  base=read(scr/'six/results.json')['measurements']
  assert len(m)==8
  changed=allchange=0
  for i in range(8):
   file=f'proposal-ledger/{i:03d}.json'
   r,g=[read(scr/w/file) for w in ['six',n]]
   assert len(g['selected'])==3 and len(g['proposals'])==6
   for x,y in zip(r['proposals'],g['proposals'],strict=True):
    assert all(x[k]==y[k] for k in ('tape_sha','sampling_seed','target_id','seed','reconstruction_seed','condition'))
    allchange+=int(x['slices']!=y['slices'])
   changed+=sum(r['proposals'][a]['slices']!=g['proposals'][b]['slices'] for a,b in zip(r['selected'],g['selected'],strict=True))
  t={k:sum(a['proposal_counts'][k] for a in m) for k in ('native_valid','topology_eligible','native_strict_graph_duplicates')}
  t.update(peak_MB=scrd['peak_MB'],changes=allchange,routed_changes=changed,wall_s=sum(a['wall_s'] for a in m),capture_s=sum(a['capture_s'] for a in m),tokens=sum(a['tokens'] for a in m),steps=sum(a['steps'] for a in m))
  if 'kv' in m[0]:
   t['equal_kv']=sum(a['kv']==q['kv'] for a,q in zip(m,base))
   t['admit']=t['equal_kv']==8 and not allchange
  elif n=='mle':t['admit']=True
  else:
   t['admit']=all(t[k]>=out['six'][k] for k in ('native_valid','topology_eligible')) and changed>0 and d['nll']<=min(d['base'],read(A/'mle-cuda.json')['nll'])
  out[n]=t
 save(A/'screening.json',out)
 return out
def root(block,k,n):return A/f'live-{block}-{k}-{n}'
def arm(block,k,n):
 p=root(block,k,n);total,g,m=ref.arm_scores(p)
 assert read(g/'results.json')['weights']==read(A/'features.json')['hashes']
 assert len(m)==8
 items=[]
 for i in range(8):
  pool=p/f'pool_{i:03d}'; req=read(pool/'queue.json'); assert len(req)==3
  rows=read(pool/'pools.json')[0]['rows'] if (pool/'pools.json').exists() else []
  sub=ref.score(pool)
  ledger=g/f'proposal-ledger/{i:03d}.json'
  v=read(ledger)['proposals'] if n!='fixed' else req
  assert len(v)==(3 if n=='fixed' else 6)
  if k==0 and block=='dev-a' and n not in ('fixed','ancestor','energy'):
   f=read(A/'screen'/n/ledger.parent.name/ledger.name)['proposals']
   assert ref.compact_trace(v)==ref.compact_trace(f),(block,n,i)
  if n in ('I11','ancestor'):
   ready=read(p/'resident_workers/shared/shared-d4.json')
   ev=read(pool/'evaluation_runtime.json')
   if ev['status']=='DELIVERED':assert ev['d4']['worker_pid']==ready['pid']
  if n in ('I11','energy'):
   assert read(p/'resident_workers/shared/deferred.json')['trace']
   assert read(p/'alignn-resident/worker-1/deferred.json')['trace']
  if n in ('I11','ancestor'):
   assert (p/'p0-resident/worker-1/energy-only.txt').exists()
  if n in ('I11','I12','ancestor','energy'):
   from speedproof import canonical
   base=root(block,k,'six')
   assert canonical(pool)==canonical(base/pool.name),(n,k,block,i,"canonical mismatch")
   assert ref.compact_trace(v)==ref.compact_trace(read(base.with_name(base.name+'-generate')/ledger.parent.name/ledger.name)['proposals'])
  seed=rosters()[block]['seeds'][k]
  assert all(a['sampling_seed']==seed+i for a in v)
  for j,a in enumerate(v):
   assert a['draw']==j
  prepared=read(pool/'evaluation/work/endpoint_records.json')
  ntokens=sum(a['forward'] for a in v)
  prompt=len(v[0]['slices'].split())-v[0]['forward']+int(v[0]['status']=='EOS')+1
  times=[read(q) for q in pool.glob('draw-*.runtime.json')]
  items.append(dict(arm=n,block=block,k=k,i=i,target=req[0]['target_id'],tape=seed+i,**sub,
      eform=sum(bool(t.get('eform_hit')) and t['valid'] for t in rows),gap=sum(bool(t.get('gap_hit')) and t['valid'] for t in rows),
      reconstructed=sum(bool(t['geometry']['valid']) for t in prepared),native=sum(t['native_parse'] for t in v),proposals=len(v),
      tok=ntokens,steps=m[i]['launches']*8+prompt+1,gen=m[i]['wall_s'],capture=m[i]['capture_s'],b3=sum(t['end']-t['start'] for t in times),full=int(sub['unique']==3)))
 return items,dict(**total,**{q:sum(r[q] for r in items) for q in ('gap','eform','reconstructed','native','proposals','tok','steps','gen','capture','b3','full')},peak=m[-1].get('peak_allocated_bytes'))
def audit():
 table={};pools=[]
 for group in rosters():
  for k in range(2):
   t={}
   for n in ['fixed','six','mle','ancestor','energy']+names:
    p=root(group,k,n)
    if not (p/'runtime.json').exists():continue
    v,t[n]=arm(group,k,n);pools.extend(v)
   if t:table[f'{group}:{k}']=t
 save(A/'blocks.json',table)
 if pools:
  with (A/'per_target.csv').open('w') as f:
   w=csv.DictWriter(f,fieldnames=pools[0]);w.writeheader();w.writerows(pools)
 return table
def total(table,phase,n):
 entries=[(key,t[n]) for key,t in table.items() if key.startswith(phase+'-') and n in t]
 if not entries:return {}
 a={q:sum(r[q] for _,r in entries) for q in entries[0][1] if q not in ('rate','peak')}
 a.update(count=len(entries),rate=60*a['unique']/a['seconds'])
 return a
def check(table,phase,n):
 t=total(table,phase,n);b=total(table,phase,'six');f=total(table,phase,'fixed');c=total(table,phase,'mle')
 if t.get('count')!=(6 if phase=='formal' else 4):return {}
 def quality(t,b):return all(t[k]>=b[k] for k in ['valid','eform','gap','joint'])
 speed=n in ('I11','I12')
 if speed:
  gates=dict(equal=t['unique']>=b['unique'],quality=quality(t,b),rate=t['rate']>=1.05*max(b['rate'],f['rate']))
 else:
  paired=[(r[n],r['six']) for key,r in table.items() if key.startswith(phase+'-')]
  gates=dict(quantity=100*t['unique']>=105*max(b['unique'],c['unique']),quality=quality(t,b) and quality(t,c),rate=t['rate']>=.95*b['rate'],paired=all(u['unique']>=v['unique'] for u,v in paired))
 if n=='I11':
  prior=total(table,phase,'ancestor');gates['added']=t['rate']>prior['rate']
 if phase=='formal':
  gates['each']=all(r[n]['rate']>1.1*r['fixed']['rate'] and quality(r[n],r['fixed']) and (speed or 100*r[n]['unique']>=105*r['six']['unique']) for key,r in table.items() if key.startswith('formal-'))
 return dict(go=all(gates.values()),gates=gates)
if __name__=='__main__':
 for n,t in screen().items():print(n,t['admit'],t.get('routed_changes'),t.get('equal_kv'))
 table=audit()
 for key,r in table.items():print(key,[(n,d['unique'],round(d['rate'],2)) for n,d in r.items()])
