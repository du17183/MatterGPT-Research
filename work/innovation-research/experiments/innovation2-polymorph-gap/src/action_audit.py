"""Retrospective, conditional opportunity only. No selection algorithm, new route or model."""
from intake import *
Q=E/'innovation2-q01-oracle'
def produce():
 p=Q/'raw/oracle-audit.json';assert sh(p.read_bytes())=='1cbddd286736994a7d78f2a733c5009292847c259bc73ca76238fec424ca85d2'
 master=read(p)['targets'];assert len(master)==64
 groups={};pairs=[]
 for p in sorted(Q.glob('raw/block-?/pool_???/pools.json')):
  g,=read(p);r=g['rows'];assert len({x['system']for x in r})==len({x['reference_gap']for x in r})==1
  assert list(range(6))==[x['draw']for x in r]
  groups[g['target_id']]=r
  for x,y in combinations(r,2):
   if not x['valid'] or not y['valid'] or x['e3']==y['e3']:continue
   pairs.append(dict(target=g['target_id'],i=x['draw'],j=y['draw'],gap_a=x['gap'],gap_b=y['gap'],goal=x['reference_gap'],sep=abs(x['gap']-y['gap']),switch=int(x['gap_hit']!=y['gap_hit']),eform_switch=int(x['eform_hit']!=y['eform_hit']),joint_switch=int(x['joint']!=y['joint'])))
 assert len(groups)==63
 emit(A/'q01_distinct.csv',pairs)
 out=[];slots=[];co=[]
 for item in master:
  t=item['target'];rr=groups.get(t)
  assert rr or all(z['frozen_empty_terminal'] for z in item['combinations'])
  if rr:
   for x in rr:
    slots.append({key:x[key]for key in ('target_id','id','draw','seed','system','valid','e3','gap','reference_gap','gap_hit','eform','eform_hit','joint')})
  for b in ['A3','A5']:
   ref=item['selected'][b];cc=item['combinations'];assert len(cc)==20
   for v in cc+[ref]:
    assert not v['metric_errors']
    if rr:
     r=[rr[j]for j in v['order']]
     assert v['gap_hit']==sum(x['gap_hit']for x in r)
     assert v['eform_hit']==sum(x['eform_hit']for x in r)
     assert v['reasonable']==sum(x['valid']for x in r)
    if b=='A5' or v is ref:co.append(dict(target=t,kind=b if v is ref else 'combo',**{k:x for k,x in v.items()if k!='path'}))
   keys=['reasonable','unique','d4_unique','eform_hit','gap_hit'];joint='joint_unique'
   allowed=[v for v in cc if all(v[k]>=ref[k]for k in keys) and len(set(v['order'])-set(ref['order']))==1 and v[joint]>ref[joint]]
   attrs=dict(has_gap=0,has_eform=0,both=0,neither=0,valid_swap=0,same_outcome=0,any_sep=0,only_gap=0,only_eform=0,only_gap_time=0,time=0,sep_gap=0,no_gap_gain=0)
   for v in allowed:
    a,b1=set(ref['order']),set(v['order']);i,=a-b1;j,=b1-a
    x,y=rr[i],rr[j];gap=v['gap_hit']>ref['gap_hit'];en=v['eform_hit']>ref['eform_hit']
    time=v['b3_service_s_sum']<=ref['b3_service_s_sum']+1e-10
    sep=x['valid'] and y['valid'] and abs(x['gap']-y['gap'])>=.5
    for k,val in [('has_gap',gap),('has_eform',en),('both',gap and en),('neither',not gap and not en),('valid_swap',x['valid']and y['valid']),('same_outcome',x['joint']==y['joint']),('any_sep',sep),('only_gap',gap and not en),('only_eform',en and not gap),('time',time),('only_gap_time',gap and not en and time),('sep_gap',sep and gap),('no_gap_gain',not gap)]:
     attrs[k]+=int(val)
   out.append(dict(target=t,base=b,goal=rr[0]['reference_gap']if rr else 'UNKNOWN',opportunities=len(allowed),**attrs))
 emit(A/'q01_slots.csv',slots);emit(A/'q01_combos.csv',co)
 emit(A/'q01_opportunity.csv',out);assert len(co)==1408
def analyze():
 pairs=rows(A/'q01_distinct.csv');o=rows(A/'q01_opportunity.csv');q=rows(A/'q01_combos.csv')
 assert len(o)==128 and len(q)==1408
 a={'pairs':len(pairs),'with_pairs':len(set(x['target']for x in pairs))}
 for k,m in [('gap',lambda x:int(x['switch'])),('sep',lambda x:float(x['sep'])>=.5),('sep_gap',lambda x:int(x['switch'])and float(x['sep'])>=.5),('sep_gap_joint',lambda x:int(x['switch'])and float(x['sep'])>=.5 and int(x['joint_switch'])),('eform',lambda x:int(x['eform_switch']))]:
  a[k]=[sum(bool(m(x))for x in pairs),len({x['target']for x in pairs if m(x)})]
 for b in ['A3','A5']:
  t=[x for x in o if x['base']==b];z={k:[sum(int(x[k]) for x in t),sum(int(x[k])>0 for x in t)]for k in list(t[0])[3:]}
  z['goals']={k:sum(1 for x in t if int(x['opportunities']) and (x['goal']=='0.0')==iszero)for k,iszero in [('zero',True),('positive',False)]}
  a[b]=z
 print(a);save(R/'q01_relevance.json',a)
if __name__=='__main__':
 if not (A/'q01_opportunity.csv').exists():produce()
 analyze()
