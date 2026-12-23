from base import *
def audit():
 d=read(A/'pre.json');r=read(A/'route.json');y=read(A/'outcomes.json')
 pairs=[];eligible=[];saved=[]
 for x,h in zip(d,r):
  data=y[x['name']];assert h['name']==x['name']and data['formula']==h['formula']and h['phase_match']==6
  if x['domain']=='q':assert h['a5']==data['a5']
  for a,b in combinations(range(6),2):
   v,w=[data['proxy'][u]for u in [a,b]]
   if not(v['valid']and w['valid']):continue
   pairs.append(dict(domain=x['domain'],pool=x['name'],target=x['target'],formula=h['formula'],a=a,b=b,distinguished=int(v['e3']!=w['e3']),de=v['eform']-w['eform'],dg=v['gap']-w['gap'],e_switch=int(v['eform_hit']!=w['eform_hit']),g_switch=int(v['gap_hit']!=w['gap_hit']),j_switch=int(v['joint']!=w['joint'])))
  if x['domain']!='q':continue
  b=data['comb'][h['a5']]
  assert len(data['comb'])==20
  for n,v in enumerate(h['swaps']):
   t=data['comb'][v['subset']];delta=np.subtract(t['y'],b['y']);typ=classify(delta)
   p,i=data['proxy'][v['out']],data['proxy'][v['add']]
   eligible.append(dict(block=x['block'],target=x['target'],seed=x['seed'],formula=h['formula'],a5=h['a5'],action=n,**v,kind=typ,**dict(zip(metric,delta)),diff_s=t['s']-b['s'],out_valid=p['valid'],in_valid=i['valid'],out_joint=p['joint'],in_joint=i['joint'],out_sha=p['geom_sha'],in_sha=i['geom_sha']))
  saved.append(dict(target=x['target'],**dict(zip(metric,b['y'])),s=b['s']))
 assert len(eligible)==576 and sum(z['kind']=='win'for z in eligible)==26
 assert len({z['target']for z in eligible})==64
 put(A/'proxy_pairs.csv',pairs);put(A/'actions.csv',eligible);put(A/'baseline.csv',saved)
 tables={'A5':{k:sum(v[k] for v in saved)for k in metric+['s']}}
 for name,p in [('all',eligible),('native',[z for z in eligible if z['native_add']]),('legal',[z for z in eligible if z['allowed']]),('legal_cost',[z for z in eligible if z['allowed']and z['diff_s']<=1.e-10])]:
  w=[z for z in p if z['kind']=='win'];g={z['target'] for z in w}
  aa=sum(max([v['joint_unique']for v in w if v['target']==t]+[0]) for t in g)
  tables[name]=dict(total=len(p),counts=Counter(z['kind']for z in p),targets=len(g),safe_oracle=104+aa,positive_units=sum(max(0,z['joint_unique'])for z in p),negative_units=sum(max(0,-z['joint_unique'])for z in p),win_same_key=sum(z['same_key']for z in w),win_same_joint=sum(z['out_joint']==z['in_joint']for z in w),fall={k:sum(z[k]<0 for z in p)for k in metric},affected_targets=len({v['target']for v in p}))
 print(tables);save(R/'headroom.json',tables)
 stat=[]
 for dom in ['J','X','q','pilot']:
  if dom in ['J','X']:
   v=rows(A/f'pairs_{dom}.csv')
   for k in (['ref_ok','strict'] if dom=='J'else['ref_ok']):
    for label,s in [('all',v),('same',[x for x in v if int(x['same'])])]:
     z=[x for x in s if int(x[k])]
     stat.append(dict(domain=dom,level=k,phase=label,pairs=len(z),formula=len({x['formula']for x in z}),dE=sum(abs(float(x['dE']))>=.10 for x in z),dg=sum(abs(float(x['dG']))>=.5 for x in z),both=sum(abs(float(x['dG']))>=.5 and abs(float(x['dE']))>=.10 for x in z)))
  else:
   a=[v for v in pairs if v['domain']==dom]
   for name,z in [('valid',a),('E3_different',[v for v in a if v['distinguished']])]:
    stat.append(dict(domain=dom,level=name,phase='same',pairs=len(z),formula=len({x['formula']for x in z}),dE=sum(abs(x['de'])>=.1 for x in z),dg=sum(abs(x['dg'])>=.5 for x in z),both=sum(abs(x['dg'])>=.5 and abs(x['de'])>=.1 for x in z)))
 put(R/'source_counts.csv',stat)
if __name__=='__main__':audit()
