from dataset import *
def main():
 data=[json.loads(s) for s in (B/'data/views.jsonl').open()]
 flags=[json.loads(s) for s in (B/'raw/numerical_flags.jsonl').open()]
 probes=read(B/'data/split.json');stats=Counter();exclude=set()
 with (B/'data/quarantine.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['row','group','components','cycle_rank','index_if_rank3','any_log','historical_caution'])
  for i,(r,(g,x,fl)) in enumerate(zip(data,flags,strict=True)):
   assert g==r['group']
   warning=any(y[-1] for y in fl)
   caution=g in ('cif_0308','cif_1081','cif_1478')
   stats.update(dict(n=1,warning=int(warning),not_connected=int(x[0]!=1),not_rank3=int(x[1]<3),nonunit_rank3=int(x[1]==3 and x[2]!=1),graph_flag=int(x!=[1,3,1]),warning_and_graph=int(warning and x!=[1,3,1])))
   if warning or x!=[1,3,1] or caution:
    w.writerow([i,g,*x,int(warning),int(caution)]);exclude.add(i)
 # Preserve prior split boundaries. No replacement from validation or holdout.
 prior=set().union(*(v for k,v in historic_exposure().items() if B.name not in k))
 used=set(askey(data[i]) for i in probes['train4k']+probes['validation']+probes['unopened_mp'])
 clean=[i for i,r in enumerate(data) if i not in exclude and len(askey(r))>=2 and askey(r) not in prior and askey(r) not in used]
 random.Random(12142027).shuffle(clean)
 def replace(i):
  if i not in exclude:return i
  while (j:=clean.pop())>=0:
   k=askey(data[j])
   if k not in used:used.add(k);return j
 refreshed={k:list(map(replace,probes[k])) for k in ['train4k','validation','unopened_mp']}
 refreshed['train1k']=refreshed['train4k'][:1000]
 sel=refreshed['train4k']+refreshed['validation']+refreshed['unopened_mp']
 assert set(sel).isdisjoint(exclude)
 assert len({askey(data[i]) for i in sel})==len(sel)==4512
 for k in ['material','cif_sha256','z0']:
  assert len({data[i][k] for i in sel})==4512
 assert len({tuple(v) for i in sel for v in data[i]['views']})==13536
 save(B/'data/clean_reserve.json',refreshed)
 import statistics as st
 sens={}
 for f in [*sorted((B/'raw').glob('probe-*.csv')),B/'raw/matched-init-9301.csv']:
  d={int(x['row']):x for x in csv.DictReader(f.open())}
  res={}
  for n in ('train1k','train4k','validation'):
   a=[d[i] for i in probes[n] if i not in exclude]
   res[n]=dict(n=len(a),ESS=st.mean(float(x['ess']) for x in a),nontrivial=sum(float(x['second'])>.001 for x in a),maximum=st.mean(float(x['max_weight']) for x in a))
  sens[f.stem]=res
 out=dict(counts=stats,quarantined=len(exclude),clean=len(data)-len(exclude),replacements={k:len(exclude.intersection(v)) for k,v in probes.items()},analysis=sens)
 save(B/'raw/sensitivity.json',out);print(out)
if __name__=='__main__':main()
