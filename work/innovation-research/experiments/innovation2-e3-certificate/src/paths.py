from base import *
from pymatgen.core import Lattice,Structure
import ctypes as ct
kernel=ct.CDLL(os.environ['CERT_LIB'])
ptr=ct.c_void_p
for name in ['info','lattice','order_possible','hnf_possible']:
 f=getattr(kernel,name);f.restype=ct.c_int
 f.argtypes=[ptr,ptr]+([ct.c_int,ct.c_int] if name.endswith('possible') else [])
class MetricProbe(Lattice):
 # Stop the installed metric reducer at the request for a basis. Never mutate the installed class.
 def find_mapping(self,other_lattice,ltol=1e-5,atol=1,skip_rotation_matrix=False):
  assert skip_rotation_matrix
  self.pending=(other_lattice,float(ltol),float(atol))
  return (self,None,None)
def info(lat):
 z=np.zeros(21,dtype=np.float64);z[:9]=lat.matrix.ravel()
 if not kernel.info(z.ctypes.data,z.ctypes.data):return None
 return z
def realized(old,red,inv=None):
 if red==old.lattice:return old.copy()
 return Structure(red,old.species_and_occu,old.cart_coords,coords_are_cartesian=True,to_unit_cell=True,site_properties=old.site_properties,labels=old.labels,charge=old._charge)
def explicit(s,lat,z,idx,g):
 xyz=s.frac_coords[idx] if lat==s.lattice else lat.get_fractional_coords(s.cart_coords[idx])
 xyz=np.ascontiguousarray(xyz,dtype=np.float64)
 return bool(kernel.hnf_possible(z.ctypes.data,xyz.ctypes.data,len(idx),g))
class Record:
 def __init__(self,s,mode,m,counter):
  self.s=s;self.ready=None;self.red=None;self.pending=None;self.z=None;self.n=len(s)
  if mode=='B':self.native(m);return
  if not(s.is_ordered and all(s.lattice.pbc)) or len(s)>256 or not np.all(np.abs(s.frac_coords)<1e4):
   self.native(m);self.z=None;return
  sp=collections.defaultdict(list)
  for i,site in enumerate(s):sp[site.species_string].append(i)
  grp=min(sorted(sp.values(),key=lambda inds:s[inds[0]].species_string),key=len)
  g=math.gcd(*map(len,sp.values()))
  if g==1:counter['coprime']+=1
  if g>12 or (mode=='C' and g>1):self.native(m);return
  raw=info(s.lattice) if mode in ('E','F') else None
  pre=(g==1)
  if mode=='F' and g>1 and raw is not None:
   coords=np.ascontiguousarray(s.frac_coords[grp],dtype=np.float64)
   pre=not kernel.order_possible(raw.ctypes.data,coords.ctypes.data,len(grp),g)
   if pre:counter['order_certificate']+=1
  if raw is not None and pre:
   probe=MetricProbe(s.lattice.matrix)
   probe.get_niggli_reduced_lattice()
   ideal,t,a=probe.pending
   lengths=ideal.lengths
   # Hadamard bound on volume of every candidate: exclude index >=2. Guard allclose shortcut.
   if math.prod(lengths)*(1+t+2e-7)**3 < 1.99999*raw[12] and max(raw[9:12])*max(raw[13:16])<1000:
    z=raw;z[13:16]=lengths;z[16:19]=ideal.angles;z[19]=t;z[20]=a
    self.z=z;self.pending=probe.pending;counter['delayed']+=1;return
  lat=s.lattice.get_niggli_reduced_lattice()
  self.red=lat;self.z=info(lat)
  if self.z is None:self.native(m);return
  if not pre and explicit(s,lat,self.z,grp,g):
   counter['primitive_call']+=1
   self.ready=realized(s,lat).get_primitive_structure()
   self.n=len(self.ready);self.z=info(self.ready.lattice)
  elif not pre:counter['hnf_certificate']+=1
 def native(self,m):
  self.ready=prepare(m,{0:self.s})[0];self.z=info(self.ready.lattice);self.n=len(self.ready)
 def ensure(self,counter):
  if self.ready is None:
   if self.pending is not None:
    metric,t,a=self.pending
    r=self.s.lattice.find_mapping(metric,t,atol=a,skip_rotation_matrix=True)
    if r is None:raise ValueError('source basis recovery failed')
    self.red=r[0] if np.linalg.det(r[0].matrix)>0 else Lattice(-r[0].matrix)
    counter['recovered']+=1
   self.ready=realized(self.s,self.red)
  return self.ready
def cmp(m,s,t,counter):
 if s.n!=t.n:counter['size_skip']+=1;return False
 if s.z is not None and t.z is not None:
  test=kernel.lattice(s.z.ctypes.data,t.z.ctypes.data)
  if test==0:counter['lattice_skip']+=1;return False
  if test==2:counter['oversize']+=1
 counter['native']+=1
 return baseline(m,s.ensure(counter),t.ensure(counter))
def run(method,tasks,pts):
 m=freeze();m._get_reduced_istructure.cache_clear()
 c=collections.Counter();out={};meas={};vals=[]
 groups=grouped(tasks)
 # all targets in each timed replay, including repeated and identity pairs
 start=clock()
 for tag,ts in groups.items():
  tick=clock();ids,pairs=unique(ts)
  if method=='A':st=prepare(m,{i:pts[i]for i in ids})
  elif method!='native':st={i:Record(pts[i],method,m,c) for i in ids}
  post=clock()
  for a,b in pairs:
   for i,j in ((a,b),(b,a)):
    if method=='native':ok=m.fit(pts[i],pts[j])
    elif method=='A':ok=baseline(m,st[i],st[j])
    else:ok=cmp(m,st[i],st[j],c)
    out[i,j]=int(ok)
  vals.extend([(out[t['a'],t['b']],out[t['b'],t['a']]) if t['a']!=t['b']else (1,1)for t in ts])
  meas[tag]=(post-tick,clock()-post)
 total=clock()-start
 return vals,total,meas,c
