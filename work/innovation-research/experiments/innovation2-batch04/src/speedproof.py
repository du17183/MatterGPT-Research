from assess import *
def canonical(pool):
 if (pool/'pools.json').exists():
  panel=read(pool/'pools.json')[0]
  seen=[{k:t.get(k) for k in ['id','valid','geom_sha','standard_sha','cif_sha','P0','eform','gap','e3','eform_hit','gap_hit','joint']} for t in panel['rows']]
  delivered=read(pool/'pipeline_result.json')['pools'][0]
  return seen,delivered['selected_ids'],panel['distance']
 return [],[],[]
def compare():
 result={}
 for n in ['I11','I12','ancestor','energy']:
  q=[]
  for group in rosters():
   for k in [0,1]:
    a,b=root(group,k,'six'),root(group,k,n)
    if not (b/'runtime.json').exists():continue
    for j in range(8):
     p=a/f'pool_{j:03d}';u=b/f'pool_{j:03d}'
     x,y=canonical(p),canonical(u)
     def same(t):return all(h[t]==z[t] for h,z in zip(x[0],y[0],strict=True))
     ta,tb=read(p/'evaluation_runtime.json'),read(u/'evaluation_runtime.json')
     q.append(dict(group=group,seed=k,pool=j,rows_equal=x[0]==y[0],order=x[1]==y[1],distance=x[2]==y[2],cif_equal=same('cif_sha'),e3_equal=same('e3'),p0_equal=same('P0'),alignn_equal=same('gap') and same('eform'),last_proxy=max(((tb[r]['last_proxy_finished'],r) for r in ('p0','alignn') if r in tb),default=(None,None))[1]))
  result[n]=q
  print(n,len(q),{k:sum(not v[k] for v in q) for k in ('order','distance','e3_equal','p0_equal','alignn_equal','rows_equal','cif_equal')})
 save(A/'speedproof.json',result)
if __name__=='__main__':compare()
