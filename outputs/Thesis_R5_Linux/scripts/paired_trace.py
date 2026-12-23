"""Match two frozen outputs by their full request identifier. No model calls."""
import os,json,csv,collections,hashlib,itertools
from pathlib import Path as P
def read(f):return json.loads(f.read_text())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
root=P(os.environ['T'])/'raw'
dir0=root/'P116/data/test'
p0=dir0/'generated.json';p1=dir0/'pools.json';p2=root/'test/generated.json'
key=read(P('figure_data/checked.json'))['case']['request'].split(':',1)[1]
pairs={r['record_id']:r for r in read(p0)}
res={r['id']:r for pool in read(p1) for r in pool['rows']}
assert len(pairs)==len(res)==6144 and pairs.keys()==res.keys()
def edges(r):
 w=r['slices'].split()
 assert w[len(r['prompt'])-1]=='0'
 e=w[len(r['prompt'])-1:]
 return [e[i:i+3] for i in range(0,len(e)-2,3)]
def report(A,B):
 for attr in ('request_id','prompt','prompt_sha256','sampling_seed','reconstruction_seed','draw_index','condition','target_id','target_system','training_seed','rng_stream_id','tape_sha256','atom_symbols','reference_gap'):
  assert A[attr]==B[attr],attr
 a,b=A['token_ids'],B['token_ids']
 n=len(A['atom_symbols'])
 ix=next((i for i,(x,y) in enumerate(itertools.zip_longest(a,b)) if x!=y),None)
 if ix is not None: assert ix>=len(A['prompt'])
 return {'request':A['request_id'],'n':n,'first_token_index_0':ix,'first_suffix_pos_1': None if ix is None else ix-len(A['prompt'])+1,
 'same_readout':A['slices']==B['slices'],'native_raw':res[A['record_id']]['native'],'native_constrained':res[B['record_id']]['native'],
 'valid_raw':res[A['record_id']]['valid'],'valid_constrained':res[B['record_id']]['valid']}
out=[];mids={}
for r in sorted(k[3:]for k in pairs if k.startswith('C0:')):
 a,b=(pairs[u+':'+r] for u in ('C0','C2'))
 m=report(a,b);out.append(m)
 if r!=key:continue
 for x in [a,b]:
  e=edges(x)
  assert len(e)*3+len(x['prompt'])-1==len(x['slices'].split())
  seen=set();example=[]
  for i,g in enumerate(e,1):
   endpoints={int(g[0]),int(g[1])}
   st=sorted(seen)
   seen|=endpoints.intersection(range(m['n']))
   example.append(dict(i=i,edge=g,covered_before=st,covered_after=sorted(seen),oob=bool(endpoints.difference(range(m['n'])))))
  mids[x['policy']]=dict(row=x,graph_records=example,outcome={k:res[x['record_id']][k] for k in ['valid','native','geometry_status']})
 e0,e1=edges(a),edges(b)
 t=next(j for j,(u,v) in enumerate(zip(a['slices'].split(),b['slices'].split())) if u!=v)
 assert t==m['first_token_index_0']==49 and e0[:7]==e1[:7] and e0[7]==['0','5','ooo'] and e1[7]==['0','4','ooo']
 assert e0[16]==['0','18','+o+'] and [i['i'] for i in mids['C0']['graph_records'] if i['oob']][0]==17
 assert not any(i['oob'] for i in mids['C2']['graph_records'])
 assert not m['native_raw'] and m['valid_constrained']
 print('case',m, 'edge17',e1[16])
assert len(out)==3072
replay=[x for x in read(p2) if x['request_id']==key]
assert len(replay)==2
for z in replay:
 for f in ['slices','token_ids','training_seed','prompt_sha256','tape_sha256','condition','sampling_seed','target_id','reconstruction_seed']:assert z[f]==mids[z['policy']]['row'][f]
print('raw vs constrained',collections.Counter((x['first_token_index_0'] is None,x['valid_raw'],x['valid_constrained'])for x in out))
print('case',[(x['row']['target_id'],len(x['graph_records']),x['outcome'])for x in mids.values()])
with open('evidence/paired_prefix.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
P('figure_data/paired_trace.json').write_text(json.dumps(dict(source_sha256={str(p.relative_to(root)):sha(p) for p in (p0,p1,p2)},cases=mids),ensure_ascii=False,indent=2))

