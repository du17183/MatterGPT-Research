from common import *
import predict as p,external as ev
from concurrent.futures import ProcessPoolExecutor
def infer(q):
 f=q['formula'];els=tuple(sorted(f))
 direct=sorted(v for t in T for v in p.direct(t,els,f))
 lifted=sorted(o for t in T if (o:=p.lift(t,els,f))!=None)
 arms={}
 for m,pool in banks.items():
  b=[v for v in direct if v[2] in pool]
  u=[v for v in lifted if v[2] in pool]
  base=p.select(b)
  variants={'B1':base,'B2':p.vote(b),'B3ref':p.select([v for v in u if not p.is_direct(v)],base),'U':p.select(u)}
  for s,res in variants.items():
   for o in res:
    assert reduced([o[3][j] for j in p.byid[o[2]][4]])==f
   arms[m+'_'+s]=[{'donor':o[2],'labels':o[3]} for o in res]
 return dict(id=q['id'],arms=arms)
if __name__=='__main__':
 for line in (C/'transfer.sha256').read_text().splitlines():
  dg,f=line.split();assert sha((B/f).read_bytes())==dg
 refs=get(R/'acquired.json');qs=get(D/'external_queries.json')
 banks={'First':set(refs['All'][:1000]),'All':set(refs['All'])}|{m:set(v) for m,v in refs.items() if m.startswith('Random')}
 ev.library={t['id']:t for t in get(D/'templates.json')}
 T=list(map(p.source_info,ev.library.values()));p.byid={v[0]:v for v in T}
 assert [v[0] for v in T]==refs['All']
 if sys.argv[1]=='shortlist':
  mat=get(D/'chemical_cost.json')
  p.cost={(x,y):d for x in mat for y,d in zip(mat,mat[x],strict=True)}
  with ProcessPoolExecutor(8) as pool:output=list(pool.map(infer,qs,chunksize=3))
  save(R/'transfer_shortlist.json',output)
  print(len(output),'queries,',len(output[0]['arms']),'comparisons')
 elif sys.argv[1]=='score':
  for line in (C/'transfer_plans.sha256').read_text().splitlines():
   dg,f=line.split();assert sha((B/f).read_bytes())==dg
  out=get(R/'transfer_shortlist.json')
  ev.queries={r['id']:r for r in qs}
  data,h=ev.jar();assert h==get(D/'external_exclusion.json')['jar_sha']
  ev.y={r['jid']:r['atoms'] for r in data if r['jid'] in ev.queries}
  ev.states={m:banks[m.split('_')[0]] for m in out[0]['arms']}
  with ProcessPoolExecutor(8) as pool:rows=[t for a in pool.map(ev.evaluate,out,chunksize=2) for t in a]
  emit(R/'transfer_matches.csv',rows)
  print(len(rows),'slots,',len({x['key'] for x in rows if x['key']}),'distinct assignments')
  old={(r['target'],r['arm']+'_B1',int(r['rank'])):r for r in read(R/'external_matches.csv') if r['arm'] in banks}
  for r in rows:
   k=(r['target'],r['arm'],r['rank'])
   if k in old:
    a=old.pop(k);assert all(str(r[s])==a[s] for s in ['key','hit','status','forward','reverse'])
  assert not old
  print('9 archived banks matched identical B1 slots in both directions')
 else:raise ValueError()
