"""Self-contained checks of selection denominators, replay rates, source conditions and post-hoc measurements."""
import csv,collections,numpy as np
from pathlib import Path as P
def rows(p):return list(csv.DictReader(open('evidence/'+p+'.csv',encoding='utf-8-sig')))
t={x['id']:x for x in rows('prompt_targets')}
assert len(t)==128
for k in ['group_ok','system_ok','order_ok','prefix_ok','full_hash_ok']:
 assert all(x[k]=='True' for x in t.values())
assert all(len(set(collections.Counter(x['declarations'].split()).values()))==1 and len(set(x['declarations'].split()))==3 for x in t.values())
assert sum(x['system_001']!=x['system']for x in t.values())==10
pair=rows('prompt_pairs');gen={a+':'+x['request']:x['target']for x in pair for a,s in [('C0','raw'),('C2','constrained')]if int(x[s])}
for r in pair:assert r['prompt_sha']==t[r['target']]['prompt_sha'] and int(r['both_prefixes_verified'])
post=rows('output_sg')
assert len(post)==4895 and {r['record']:r['target']for r in post}==gen
assert not any(r['error']for r in post)
for arm in ['C0','C2']:
 rr=[r for r in post if r['arm']==arm]
 print('same SG (.01), same system (.10)',arm,len(rr),sum(x['group_001']==t[x['target']]['sg']for x in rr),sum(x['system_010']==t[x['target']]['system']for x in rr))
for arm in ['A00','A10','A01','A11']:
 a=[r for r in rows('ablation_requests')if r['arm']==arm]
 print(arm,{k:sum(int(r[k])for r in a)for k in ['invalid_end','premature','native','valid','joint']})
r=rows('cohort32')
assert len(r)==32 and all(z['target']in t for z in r)
assert sum(int(z['same_requests']) for z in r)==28
print('overlap',collections.Counter(z['earlier'] for z in r))
rates={}
for a in rows('replay32'):
 k=a['arm']
 n=sum(int(q[k+'_unique'])for q in r)
 speed=n*60/float(a['replay_end_to_end_wall_s'])
 rates[k]=speed
 assert abs(speed-float(a['replay_d4_reasonable_unique_per_min']))<1e-8
 print(k,n,speed)
print('fixed constrained generation and both changed (%)',[(rates['A3']/rates[k]-1)*100 for k in ['A1','A0']])
g=np.random.default_rng(407410)
assert [(a['category'],a['target']) for a in r]==sorted((a['category'],a['target'])for a in r)
w=np.hstack([g.multinomial(16,[1/16]*16,size=20000)for _ in range(2)])
diff=np.array([(int(x['A3_unique'])-int(x['A0_unique']))/9 for x in r])
print('stratified CI (pp)',np.quantile(w@diff/32,[.025,.975])*100)
print('PASS')
