"""W48 descriptive transfer. Matched profiles stay together at the panel level."""
from history import *
import itertools
roster=rosters()
plan=read(B/'config/protocol.json')
arms=plan['arms']
paths=['ref','small','large','cpu3','ck2','ck3']
guard=['valid','eform','gap','joint']
def pct(a,b):return 100*(a/b-1)
def collect(blocks,keys):
 agg={}
 for n in arms:
  rs=[blocks[k][n] for k in keys]
  t={f:sum(z[f] for z in rs) for f in 'seconds proposals valid unique eform gap joint tok native reconstructed full steps gen b3 guard_count p0_service alignn_service'.split()}
  t.update(rate=60*t['unique']/t['seconds'],blocks=len(keys),N=sum(z['count'] for z in rs),max_worker_rss_mib=max(z['rss_max_mib'] for z in rs))
  agg[n]=t
 return agg
def pair(k,t):
 r=roster[k];u=t['auto'];f=t['fixed']
 diff={x:u[x]-f[x] for x in guard}
 assert all(t[n][q]==u[q] for n in ('six','plain','jit') for q in (*guard,'unique','reconstructed','native','tok','steps','signature','p0_hash','alignn_hash'))
 out=dict(block=k,profile=r['profile'],count=r['count'],workers=r['workers'],checkpoint=r['checkpoint'],seed=r['seeds'][0],fixed_U=f['unique'],auto_U=u['unique'],**{x+'_delta':diff[x] for x in diff})
 out.update({n+'_seconds':z['seconds'] for n,z in t.items()})
 out.update({n+'_rate':z['rate'] for n,z in t.items()})
 out.update({n+'_gain':pct(u['rate'],t[n]['rate']) for n in arms[:-1]})
 out.update({n+'_saved':t[n]['seconds']-u['seconds'] for n in arms[:-1]})
 out.update(speed=u['rate']>1.10*f['rate'],guard=min(diff.values())>=0,slack=u['unique']*f['seconds']/(1.1*f['unique'])-u['seconds'],same_speed=u['rate']>1.1*t['six']['rate'])
 return out
def summary(blocks,keys,pairs):
 a=collect(blocks,keys)
 scores={};rows=[pairs[k] for k in keys]
 for n in arms[:-1]:
  z=[v[n+'_gain'] for v in rows];s=[v[n+'_saved'] for v in rows]
  scores[n]=dict(gain=pct(a['auto']['rate'],a[n]['rate']),lo=min(z),hi=max(z),median=st.median(z),better=sum(v>0 for v in z),over10=sum(v>10 for v in z),median_s=st.median(s))
 return dict(arms=a,effects=scores,both=sum(v['guard'] and v['speed'] for v in rows),quality=sum(v['guard'] for v in rows),n=len(keys))
def extra(blocks):
 ps=[];ts=[];pairs={};same=[]
 for k,t in blocks.items():
  pairs[k]=pair(k,t)
  for n,z in t.items():
   d=root(k,0,n)
   events,row=path(d,z)
   ps+=events;ts.append(dict(block=k,arm=n,**row))
   rg=read(d/'resident_workers/shared/ready.json')
   assert rg['threads']==1
   for i,c in [('p0',12),('alignn',14)]:assert int(read(d/f'{i}-resident/worker-1/launch.json')['core'])==c
   for f in d.glob('pool_*/draw-*.runtime.json'):
    r=read(f);c=str(r['cpu_core'])
    assert c in rg['workers']
    if r['outcome']!='GENERATION_FILTER':assert r.get('worker_pid')==rg['workers'][c],(f,r)
  if k.split('-')[1] in ('small','large','cpu3') and k[0]+'-ref' in blocks:
   for i in range(min(roster[k]['count'],8)):
    x,y=[root(q,0,'six') for q in (k,k[0]+'-ref')]
    ledgers=[read(p.with_name(p.name+'-generate')/f'proposal-ledger/{i:03d}.json') for p in (x,y)]
    same.append(dict(block=k,i=i,tape=roster[k]['seeds'][0]+i,proposals=ref.compact_trace(ledgers[0]['proposals'])==ref.compact_trace(ledgers[1]['proposals']),queue=ledgers[0]['selected']==ledgers[1]['selected'],delivery=canonical(x/f'pool_{i:03d}')==canonical(y/f'pool_{i:03d}')))
 write('events.csv',ps);write('paths.csv',ts);write('pairs.csv',list(pairs.values()))
 if same:write('across_loads.csv',same)
 return pairs,same,ts
def main():
 blocks={k.split(':')[0]:v for k,v in read(A/'blocks.json').items()}
 assert not read(A/'differences.json')
 pairs,same,ts=extra(blocks)
 sections={}
 for f in paths+list('abc')+['overall']:
  keys=[k for k in blocks if f in k.split('-') or f=='overall']
  if keys:sections[f]=summary(blocks,keys,pairs)
 rows=[]
 for f,v in sections.items():
  for n,b in v['arms'].items():rows.append(dict(scope=f,arm=n,**b))
 write('aggregate.csv',rows)
 slots=list(csv.DictReader((A/'slots.csv').open()))
 receipt={}
 for n in arms:
  q=[s for s in slots if s['arm']==n]
  receipt[n]=dict(slots=len(q),reached=sum(t['reached_b3']=='True' for t in q),traces=sum(int(t['recorded_traces'])>0 for t in q),
    scalar=sum(int(t['physical']) for t in q),cif_files=sum(bool(t['file_sha']) for t in q))
 shots=sections['overall']
 print('blocks',len(blocks),'valid, U, throughput',[(n,v['valid'],v['unique'],round(v['rate'],2)) for n,v in shots['arms'].items()])
 print('gains/wins',[(a,round(v['gain'],2),v['better']) for a,v in shots['effects'].items()],'guard+speed',shots['both'])
 if len(blocks)<18:return
 assert len(same)==60
 assert sum(v['slots'] for v in receipt.values())==2340 and sum(v['proposals'] for v in shots['arms'].values())==4212
 assert len({tuple(receipt[n].values()) for n in arms if n!='fixed'})==1
 sensitivity=[]
 for n in arms[:-1]:
  for omit in 'abc':
   q=collect(blocks,[k for k in blocks if not k.startswith(omit)])
   sensitivity.append(dict(versus=n,omit=omit,effect=pct(q['auto']['rate'],q[n]['rate'])))
 write('drop_one_panel.csv',sensitivity)
 # Equal-weight empirical resampling of three whole panels, including all within-panel repetitions.
 combos=[]
 for sample in itertools.product('abc',repeat=3):
  q=collect(blocks,[k for a in sample for k in blocks if k[0]==a])
  combos.append(dict(sample=''.join(sample),**{n:pct(q['auto']['rate'],q[n]['rate']) for n in arms[:-1]}))
 write('panel_resampling.csv',combos)
 ranges={n:[min(x[n] for x in combos),max(x[n] for x in combos)] for n in arms[:-1]}
 other={q:sum(not x[q] for x in same) for q in ('proposals','queue','delivery')}
 print('receipt',receipt['auto'],'cross',other,'ranges',ranges)
 save(A/'transfer.json',dict(groups=sections,slot_details=receipt,range27=ranges,cross_load_differences=other))
if __name__=='__main__':main()
