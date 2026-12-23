"""Post-hoc diagnostics, after opening W46. No change to target or methods."""
from bound import *
from metric import evidence,Profiles,apply,LO,HI
def audit():
 cpu();check('predictions.sha256');check('blind.sha256')
 data=read(R/'w46_scores.csv');b={(r['id'],r['arm']):r for r in data}
 targets=cases(46);arms=sorted({r['arm'] for r in data})
 od=[];post=[];cert=[];bank=Profiles()
 def dec(i,a,what='match'):return int(b[i,a][what])
 for (i,s,t),p in zip(targets,load(R/'predictions.json'),strict=True):
  assert i==p['id']
  raw=dec(i,'B3');new=dec(i,'M_full')
  winners=[k for k in arms if dec(i,k)]
  od.append(dict(id=i,band=p['band'],B3=raw,M_full=new,h=new-raw,union_two=max(raw,new),union_all=int(bool(winners)),winners=' '.join(winners)))
  if not raw:
   rr=one(i,s,t);post.append(rr)
   assert rr['shape_site']!=0 or not any(k!='DLS'for k in winners)
  # Re-enumerate periodic images to a larger radius. Check actual inner / outer ordering of final metric.
  q=p['arms']['M_full'];M=np.array(q['output'])
  assert np.linalg.eigvalsh(M).min()>=LO-1.e-7 and np.linalg.eigvalsh(M).max()<=HI+1.e-7
  z=s.get_all_neighbors(12.,include_index=True,include_image=True)
  min_ratio=1.e10;gs=0;checks=0
  for idx,nb in enumerate(z):
   v=np.array([x.coords-s[idx].coords for x in nb])
   ds=np.linalg.norm(v,axis=1);seq=np.argsort(ds);ds=ds[seq];v=v[seq]
   assert len(ds)>=9 and ds[8]*1.67<12
   g=np.diff(np.log(ds[:9]));k=int(np.argmax(g))
   if g[k]<math.log(1.02):continue
   gs+=1;d1=np.einsum('ik,kl,il->i',v,M,v)
   ratio=(d1[k+1:,None]-d1[None,:k+1])/(ds[k+1:,None]**2-ds[None,:k+1]**2)
   min_ratio=min(min_ratio,ratio.min());checks+=ratio.size
  assert min_ratio>=.5-1.e-6
  cert.append(dict(id=i,protected=gs,all_pairs_12A=checks,min_ratio=min_ratio if checks else 'none',coverage=p['sites_informed'],n=p['sites']))
 emit(R/'w46_union.csv',od);emit(R/'w46_post.csv',post);emit(R/'certificates.csv',cert)
 v={k:sum(t[k] for t in od) for k in ['B3','M_full','union_two','union_all']}
 v.update({k+'_possible':sum(t[k]!=0 for t in post)for k in ['uniform_basis','uniform_site','shape_basis','shape_site','exact_lattice_witness']})
 v.update(untested_basis=sum(int(q['unimod']==-1 or q['shape_basis']==-1)for q in post),protected=sum(t['protected']for t in cert),pair_check=sum(t['all_pairs_12A']for t in cert),total_sites=sum(t['n']for t in cert),informed=sum(t['coverage']for t in cert))
 save(R/'post.json',v);print(v)
if __name__=='__main__':audit()
