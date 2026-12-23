"""Only dev targets. Necessary conditions for full anisotropic strain, not a deployed selector."""
from common import *
from scipy.optimize import linear_sum_assignment
from scipy.linalg import eigvalsh
eps=1e-6
pairs3=[(1,2),(0,2),(0,1)]
def gram_box(z,avg):
 ratio=1.05;lo,hi=1/ratio,ratio
 if avg:lo,hi=(1+lo)/2,(1+hi)/2
 ll=np.array(z.abc);a,b=ll*lo,ll*hi
 l,h=np.diag(a*a),np.diag(b*b)
 for ang,(i,j)in zip(z.angles,pairs3):
  da=1 if avg else 2
  v=[x*y*np.cos(np.deg2rad(t))for x,y,t in itertools.product((a[i],b[i]),(a[j],b[j]),(ang-da,ang+da))]
  l[i,j]=l[j,i]=min(v);h[i,j]=h[j,i]=max(v)
 return l-eps,h+eps
def coeffs():
 return np.array([t for t in itertools.product(range(-2,3),repeat=3)if math.gcd(*t)==1 and t>tuple(-i for i in t)])
Z=coeffs()
def shape_pass(v,l,h):
 # bound z G' z^T for each z separately
 q=np.einsum('ni,nj->nij',Z,Z)
 lo=np.minimum(q*l,q*h).sum(axis=(1,2))
 hi=np.maximum(q*l,q*h).sum(axis=(1,2))
 val=np.sum((Z@v)**2,axis=1)
 return bool(np.all(.88**2*val<=hi+eps) and np.all(1.12**2*val>=lo-eps))
def candidates(s,ref):
 ll=np.array(ref.lattice.abc);lim=ll.max()*1.05/.88
 extent=np.ceil(np.linalg.norm(s.lattice.inv_matrix,axis=0)*(lim+eps)).astype(int)
 uu=np.array(list(itertools.product(*(range(-n,n+1)for n in extent))))
 vectors=uu@s.lattice.matrix;lengths=np.linalg.norm(vectors,axis=1)
 choices=[np.flatnonzero((lengths>=x/1.05/1.12-eps)&(lengths<=x*1.05/.88+eps))for x in ll]
 for q in itertools.product(*choices):
  u=uu[list(q)]
  if abs(round(np.linalg.det(u)))==1:yield u,vectors[list(q)]
def uniform(v,r):
 a=Lattice(v);rat=np.array(r.lattice.abc)/np.array(a.abc)
 return np.max(abs(np.array(r.lattice.angles)-a.angles))<=2+eps and max(.88,max(rat)/1.05)<=min(1.12,1.05*min(rat))+eps
def site_radius(r):
 l,h=gram_box(r.lattice,True);ix=np.triu_indices(3);l0=math.inf
 G=r.lattice.metric_tensor
 for bits in itertools.product((0,1),repeat=6):
  V=np.zeros((3,3));V[ix]=np.where(bits,h[ix],l[ix])
  V=V+np.triu(V,1).T
  l0=min(l0,float(eigvalsh(V,G)[0]))
 # Hadamard upper bound on volume, generalized eigenvalue lower bound for distances
 return .10*(math.sqrt(np.prod(np.diag(h)))/len(r))**(1/3)/math.sqrt(l0-eps) if l0>eps else math.inf
def anchor(s,r,u,rad):
 # necessary translation free condition. For each possible image of one fixed element, species-compatible perfect matching.
 a,b=list(s.species),list(r.species)
 f,g=s.frac_coords@np.linalg.inv(u),r.frac_coords
 i=min(range(len(a)),key=lambda k:a.count(a[k]))
 mask=np.array([[x==y for y in b]for x in a])
 for j in np.flatnonzero(mask[i]):
  dist=r.lattice.get_all_distances(f-f[i],g-g[j])
  ok=mask & (dist<=2*rad+eps);ok[i]=False;ok[i,j]=True
  if not ok.any(axis=0).all()or not ok.any(axis=1).all():continue
  pairs=linear_sum_assignment(1-ok)
  if ok[pairs].all():return True
 return False
def one(i,s,t):
 m=strict();r=m._get_reduced_structure(t,True,True)
 row=dict(id=i,n=len(s),ref_n=len(r),unimod=0,uniform_basis=0,uniform_site=0,shape_basis=0,shape_site=0,exact_lattice_witness=0,site_radius='',witness_U='',stretch='')
 if len(s)!=len(r):
  for k in ['uniform_basis','uniform_site','shape_basis','shape_site']:row[k]=-1
  return row
 rad=site_radius(r);row['site_radius']=rad
 l,h=gram_box(r.lattice,False)
 for u,v in candidates(s,r):
  row['unimod']+=1
  scalar=uniform(v,r)
  if scalar:row['uniform_basis']+=1
  if not shape_pass(v,l,h):
   assert not scalar;continue
  row['shape_basis']+=1
  if not anchor(s,r,u,rad):continue
  row['shape_site']+=1
  if scalar:row['uniform_site']+=1
  if not row['exact_lattice_witness']:
   F=np.linalg.solve(v,r.lattice.matrix)
   a=np.linalg.svd(F,compute_uv=False)
   if min(a)>=.88 and max(a)<=1.12:
    pred=Structure(s.lattice.matrix@F,s.species,s.frac_coords)
    if all(pair(strict(),pred,t)):
     row.update(exact_lattice_witness=1,witness_U=u.tolist(),stretch=a.tolist())
 return row
def run():
 cpu();check('shape.sha256');check('screen.sha256')
 tab=read(R/'w45_rows.csv');out=[]
 for (i,s,t),rec in zip(cases(45),tab,strict=True):
  assert i==rec['id']
  row=dict(id=i,n=len(s),ref_n='',unimod='',uniform_basis='',uniform_site='',shape_basis='',shape_site='',exact_lattice_witness='',site_radius='',witness_U='',stretch='')
  if not int(rec['raw']):row=one(i,s,t);print(row,flush=True)
  row['raw']=int(rec['raw']);row['grid']=int(rec['oracle'])
  for k in ['uniform_basis','uniform_site','shape_basis','shape_site','exact_lattice_witness']:
   row[k+'_upper' if k!='exact_lattice_witness'else 'oracle_witness']=int(row['raw'] or row[k]!=0)
  assert row['grid']<=row['uniform_site_upper']<=row['shape_site_upper']
  out.append(row)
 emit(R/'w45_bounds.csv',out)
 info={k:sum(t[k]for t in out)for k in out[0]if k.endswith('_upper')or k in ['grid','raw','oracle_witness']}
 info['need']=load(R/'screen.json')['need'];info['release']=info['shape_site_upper']>=info['need']
 print(info);save(R/'shape.json',info)
if __name__=='__main__':run()
