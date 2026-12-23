from common import *
from pymatgen.optimization.neighbors import find_points_in_spheres
from pymatgen.core import Element
from zipfile import ZipFile
K=8
def neighborhoods(lat,frac,num,k=9,protect=False):
 mat=np.array(lat,dtype=np.float64,order='C');n=len(frac);pos=np.ascontiguousarray((np.asarray(frac)%1)@mat)
 cut=5.0
 while True:
  i,j,im,d=find_points_in_spheres(pos,pos,cut,np.ones(3,dtype=np.int64),mat,tol=1.e-9)
  order=np.lexsort((im[:,2],im[:,1],im[:,0],j,num[j],np.round(d,8),i))
  order=order[d[order]>1e-7]
  count=np.bincount(i[order],minlength=n)
  if np.min(count)>=k:
   starts=np.cumsum(count)-count
   if not protect or max(d[order[starts+k-1]])*1.67+.01<cut:break
  cut*=1.6
  if cut>90:raise ValueError('insufficient periodic neighbors')
 idx=order[starts[:,None]+np.arange(k)]
 near=num[j[idx]];r=d[idx]
 if not protect:return r,near
 vectors=pos[j]-pos[i]+im@mat
 assert np.allclose(np.linalg.norm(vectors,axis=1),d,rtol=1e-7,atol=1e-7)
 return r,near,vectors[idx],[vectors[order[a:a+b]] for a,b in zip(starts,count)]
def roster(stage):
 q=E/{45:'innovation2-b3-reuse-wave45',46:'innovation2-b3-confirmation-wave46'}[stage];p=q/'config/locked-inputs.json'
 reg={r.split(maxsplit=1)[1]:r.split()[0] for r in (q/f'W{stage}_SHA256SUMS').read_text().splitlines()}
 assert reg['config/locked-inputs.json']==sha(p.read_bytes())
 return [dict(id=r['id'],system=key(dict(r['formula'])),stage=stage) for r in load(p)]
def collect():
 cpu();assert load(R/'shape.json')['release']
 targets=roster(45)+roster(46)
 emit(A/'exclusion.csv',targets);exclude={r['system'] for r in targets}
 z=E/'innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip'
 assert sha(z.read_bytes())=='03e5af365067117d97c73b83fc74b86f79cdba4cc592b346f5aa2209a24c3925'
 with ZipFile(z)as f, f.open('jdft_3d-8-18-2021.json')as fi:data=json.load(fi)
 v=[]
 for row in data:
  a=row['atoms'];sys=key(a['elements'])
  if sys in exclude or len(a['elements'])>20:continue
  v.append(row)
 v=sorted(v,key=lambda x:sha(('shellref-'+x['jid']).encode()))[:20000]
 docs=[];allr=[];allp=[];allz=[];ix=[]
 for k,t in enumerate(v):
  a=t['atoms'];lat=np.array(a['lattice_mat']);f=np.array(a['coords'])
  if a['cartesian']:f=f@np.linalg.inv(lat)
  num=np.array([Element(x).Z for x in a['elements']],np.int16)
  r,p=neighborhoods(lat,f,num,k=K)
  allr.append(r);allp.append(p);allz.append(num);ix.extend([k]*len(num))
  docs.append(dict(id=t['jid'],system=key(a['elements']),n=len(num),sha=sha(json.dumps(a,sort_keys=True).encode())))
 assert len(docs)==20000 and not exclude & {r['system'] for r in docs}
 emit(A/'reference.csv',docs)
 np.savez_compressed(A/'shells.npz',d=np.vstack(allr),z=np.concatenate(allz),p=np.vstack(allp),idx=np.asarray(ix,np.int32))
 print(len(docs),len(ix),min(np.vstack(allr).flatten()),len(exclude),len(set(r['system'] for r in docs)),flush=True)
if __name__=='__main__':collect()
