from pathlib import Path
import pandas as pd,numpy as np
def read(n):return pd.read_csv('raw/'+n+'.csv')
def report(n,x):
    print(n,x.to_string(index=False))
    x.to_csv('results/'+n+'.csv',index=False)
q=read('p406_per_case')
a=read('c2_requests').query("panel=='P116'")
u=read('old_endpoints').set_index('id')
for p in ['C0','C2']:
    assert np.array_equal(a[p].values,u.loc[p+':'+a.request,'valid'].astype(int).values)
p=q.merge(a.assign(case_id='C2:'+a.request)[['case_id','target','seed','cell','request']],on='case_id',validate='many_to_one')
assert len(p)==116 and p.target.nunique()==58 and p.case_id.nunique()==58
p.to_csv('results/overlap.csv',index=False)
rr=[]
for k,j in p.groupby('protocol'):
    rr.append(dict(protocol=k,subjects=len(j),distinct_target=j.target.nunique(),timing=100*(1-j.b3_seconds.sum()/j.serial_seconds.sum()),cases=(j.status=='UNIQUE_CIF').sum(),same_trace=j.trajectory_exact.eq(True).sum(),same_CIF=j.cif_bytes_exact.eq(True).sum(),np_same=j.numpy_trajectory_exact.eq(True).sum()))
report('P406_audit',pd.DataFrame(rr))
assert (read('c2_verified').state_errors==0).all()
d=read('teacher').fillna('')
s=d[d.remove=='static'].set_index('request')
f=d[d.remove=='stop'].set_index('request')
assert ((s.position==f.position)&(s.new==f.new)).all()
assert d[d.remove=='C2'].steps.sum()==451799
cs=pd.read_csv('results/C2_check_logits.csv')
assert (cs.n==cs.same_position).all() and (cs.n==cs.same_token).all()
trip=pd.read_csv('results/TRF_pairs.csv')
assert (trip.match.eq(True)&trip.property_guard.eq(True)).sum()==69
y=pd.read_csv('results/effects.csv')
j=y[(y.source=='W47')&(y.control=='G')&(y.subset=='all')]
rr=[]
for k,h in j.groupby('protocol'):
    z=h.set_index('metric')
    t=z.loc['wall_s'];s=z.loc['solver_s']
    rr.append(dict(protocol=k,complete_before=t.base,complete_after=t.test,solver_before=s.base,solver_after=s.test,solver_share=100*s.base/t.base,isolated_pct=100*(s.base-s.test)/t.base,actual_pct=t.pct,residual_s=(t.test-s.test)-(t.base-s.base)))
report('W47_decomposition',pd.DataFrame(rr))
assert pd.read_csv('results/rounds.csv').query("control=='Q' and metric=='wall_s'").pct.min()>0
assert (read('minimal').exact==1).all()
assert len(q)==116
print('PHASE2_CHECK_OK')
