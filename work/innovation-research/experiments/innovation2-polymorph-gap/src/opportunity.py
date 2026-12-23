"""Conditional upper bound given retrospectively known proxy gaps on Q01. Preserve frozen set-level outcomes."""
from intake import *
from itertools import permutations
data=rows(A/'q01_combos.csv');by=collections.defaultdict(dict)
for h in rows(A/'q01_slots.csv'):
 by[h['target_id']][int(h['draw'])]=h
r=collections.defaultdict(dict)
for h in data:
 h['order']=set(ast.literal_eval(h['order']))
 for k in ('reasonable','unique','d4_unique','eform_hit','gap_hit','joint_unique'):h[k]=int(h[k])
 r[h['target']].setdefault(h['kind'],[]).append(h)
assert len(r)==64
def valid(w):return w['valid']=='True'
def counts(base):
 out=[]
 for t,tab in r.items():
  b,=tab[base];w=by[t];cc=tab['combo']
  assert len(cc)==20
  y='joint_unique'
  d=dict(base=base,target=t,current=b[y])
  for v in cc:
   flags=['unrestricted']
   if not all(v[k]>=b[k]for k in ('reasonable','unique','d4_unique','eform_hit','gap_hit')):continue
   p=sorted(b['order']-v['order']);q=sorted(v['order']-b['order'])
   if len(p)==1:flags.append('one')
   f=set()
   for new in permutations(q):
    sep=[];cross=[];near=[]
    for a,c in zip(p,new):
     if w and valid(w[a]) and valid(w[c]):
      g,h,goal=map(float,(w[a]['gap'],w[c]['gap'],w[c]['reference_gap']))
      sep.append(abs(h-g)>=.5)
      cross.append(w[a]['gap_hit']=='False'and w[c]['gap_hit']=='True')
      near.append(abs(h-goal)<abs(g-goal))
     else:sep.append(False);cross.append(False);near.append(False)
    if any(sep):f.add('any_large')
    if all(sep):f.add('all_large')
    if all(near):f.add('all_closer')
    if all(cross):f.add('all_hit')
    if all(sep) and all(near):f.add('all_large_closer')
    if any(i and j for i,j in zip(sep,cross)):f.add('any_large_hit')
    if all(sep) and all(cross):f.add('all_large_hit')
   flags+=sorted(f)
   if len(p)==1:flags+=['one_'+k for k in sorted(f)]
   for lab in flags:
    d[lab]=max(d.get(lab,b[y]),v[y])
    if float(v['b3_service_s_sum'])<=float(b['b3_service_s_sum'])+1e-10:
     d[lab+'_time']=max(d.get(lab+'_time',b[y]),v[y])
  out.append(d)
 return out
o=counts('A3')+counts('A5')
k=sorted(set.union(*(set(x)for x in o))-{'base','target'})
out=[dict(base=r['base'],target=r['target'],**{s:r.get(s,r['current'])for s in k})for r in o]
emit(R/'conditional_ceiling.csv',out)
v={i:{s:sum(x[s]for x in out if x['base']==i)for s in k}for i in ['A3','A5']}
assert [v['A5'][s]for s in ('current','unrestricted','unrestricted_time','one_time')]==[104,115,112,112]
save(R/'conditional_ceiling.json',v)
print(v)
