import os,json
from pathlib import Path as P
import pandas as pd, numpy as np
T=P(os.environ['T']);A=P(os.environ['A'])
def read(f):return json.loads(P(f).read_bytes())
q=P('raw/test')
v={i:w for w,i in read(next(A.glob('P100_*/manifests/vocabulary.json'))).items()}
old={r['request_id']:r for r in read(T/'raw/test/generated.json') if r['policy']=='C2'}
pool=read(q/'pools.json'); rows={x['id']:x for r in pool for x in r['rows']}
gen=read(q/'evaluation/work/endpoint_records.json')
a=[]
for r in gen:
 i=r['record_id'];x=rows[i]
 n=len(r['atom_symbols'])
 t=[v[j] for j in r['token_ids'][len(r['prompt'])-1:r['logical_tokens']]]
 if t[-1]=='<':t.pop()
 idx=[int(w) for j,w in enumerate(t) if j%3!=2]
 nodes=set(int(w) for j,w in enumerate(t[:len(t)//3*3]) if j%3!=2)
 missing=len(set(range(n))-nodes)
 k=r['geometry'].get('key');s=read(q/'evaluation/work/p96/work'/k/'guarded_result.json')['wall_s'] if k else 0
 a.append(dict(arm=r['policy'],request=r['request_id'],target=r['target_id'],seed=r['training_seed'],invalid_end=int(max(idx)>=n),oob_words=sum(j>=n for j in idx),missing=int(missing>0),premature=int(missing>0 and r['terminal']=='NATURAL_EOS'),limit=int(r['terminal']=='TOKEN_LIMIT'),identical=int(old[r['request_id']]['token_ids']==r['token_ids']),logical=r['logical_tokens'],wall=s,key=k,status=x['geometry_status'],**{z:int(x[z]) for z in ['native','valid','eform_hit','gap_hit','joint']},**r['audit']))
df=pd.DataFrame(a).fillna(0)
df.to_csv('results/ablation_requests.csv',index=False)
print(pd.crosstab(df.arm,df.status).to_string())
b=pd.DataFrame([dict(arm=r['policy'],target=r['target_id'],sampling_seed=r['seed'],unique=r['pool_e3'],mean_distance=np.mean(np.array(r['distance'])[np.triu_indices(8,1)])) for r in pool])
b.to_csv('results/ablation_pool.csv',index=False)
g=df.groupby('arm').sum(numeric_only=True).drop(columns='seed')
g['unique']=b.groupby('arm').unique.sum();g['mean_dist']=b.groupby('arm').mean_distance.mean()
g['gen_s']=pd.DataFrame(read(q/'timings.json')).groupby('arm').elapsed.sum()
g['distinct_keys_s']=df.drop_duplicates(['arm','key']).groupby('arm').wall.sum()
g['n']=288
print(g.T.round(6).to_string())
g.to_csv('02_C2_Component_Results.csv')
assert len(df)==1152 and len(df.target.unique())==12 and df.groupby('request').arm.nunique().eq(4).all()
z=df.groupby(['target','arm']).sum(numeric_only=True)
z['unique']=b.groupby(['target','arm']).unique.sum()
z['distance']=b.groupby(['target','arm']).mean_distance.mean()
z.to_csv('results/by_target.csv')
boot=np.random.default_rng(1152026).multinomial(12,[1/12]*12,20000)
out=[]
for metric in ['valid','native','unique','joint','gap_hit','eform_hit','distance','invalid_end','premature','missing','limit']:
 a,h,c,d=z[metric].unstack()[['A00','A10','A01','A11']].values.T
 for name,r in [('index',(h-a+d-c)/2),('cover',(c-a+d-h)/2),('interaction',d-c-h+a),('both',d-a),('cover_given_id',d-h),('id_given_cover',d-c)]:
  delta=r*(100/24 if metric!='distance' else 1);l,u=np.percentile(boot@delta/12,[2.5,97.5])
  out.append(dict(metric=metric,contrast=name,effect=delta.mean(),lo=l,hi=u,pos=sum(r>0),neg=sum(r<0)))
pd.DataFrame(out).to_csv('results/factorial.csv',index=False)
print(pd.DataFrame(out).head(6).round(3).to_string())

