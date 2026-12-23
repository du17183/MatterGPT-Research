from opportunity import *
bounds=[];br=[]
for base in ('A3','A5'):
 for cap in [False,True]:
  margins=[]
  for t,tbl in r.items():
   b,=tbl[base];w=by[t];y='joint_unique'
   best={}
   for h in tbl['combo']:
    if cap and float(h['b3_service_s_sum'])>float(b['b3_service_s_sum'])+1e-10: continue
    if not all(h[k]>=b[k]for k in ('reasonable','unique','d4_unique','eform_hit','gap_hit'))or h[y]<=b[y]: continue
    p=sorted(b['order']-h['order']);q=sorted(h['order']-b['order'])
    if not all(valid(w[k])for k in p+q):continue
    for new in permutations(q):
     goal=float(w[p[0]]['reference_gap'])
     diffs=[abs(float(w[i]['gap'])-goal)-abs(float(w[j]['gap'])-goal)for i,j in zip(p,new)]
     if min(diffs)<=0:continue
     for n in range(1,h[y]-b[y]+1):
      if n not in best or min(diffs)>best[n][0]:best[n]=(min(diffs),p,new)
   for n,(d,p,new) in sorted(best.items()):
    margins.append(d)
    bounds.append(dict(base=base,cap=int(cap),target=t,extra_unit=n,max_min_improvement=d,take_out=p,put_in=new))
  margins.sort(reverse=True)
  initial=v[base]['current'];want=math.ceil(initial*1.05)
  assert initial+len(margins)==v[base]['all_closer'+('_time' if cap else '')]
  for i,u in enumerate(margins):
   br.append(dict(base=base,cap=int(cap),baseline=initial,desired=initial+i+1,required_margin_at_most=u,reference=int(initial+i+1==want)))
  print(base,cap,want,margins)
emit(R/'distance_margins.csv',bounds)
emit(R/'margin_frontier.csv',br)
