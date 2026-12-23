from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'parent'))
from paths import *
from pymatgen.analysis.structure_matcher import StructureMatcher
import ctypes,math
I=ct.c_int;V=ct.c_void_p
proto=[I,V,I,V,I,I,V,V,V,I]
kernel.solve.argtypes=proto+[V];kernel.solve.restype=I
kernel.repeat_solve.argtypes=[I]+proto;kernel.repeat_solve.restype=I
EPS=2e-7
def table(g):
 z=[];j=[];hn=[]
 for d in range(2,g+1):
  if g%d:continue
  for a in range(1,d+1):
   if d%a:continue
   for e in range(1,d//a+1):
    if d%(a*e):continue
    k=d//(a*e);end=len(z)+e*a*a
    for f in range(e):
     stop=len(z)+a*a
     for b,c in itertools.product(range(a),repeat=2):
      # Rational inverse H rows, last row first. Integer offsets have zero residue.
      rows=[(0,0,1/k),(0,1/e,-f/(e*k)),(1/a,-b/(a*e),(b*f-c*e)/d)]
      z.append(tuple(tuple(v-round(v) for v in r)for r in rows));j.append((end,stop))
      hn.append([[a,b,c],[0,e,f],[0,0,k]])
 return z,j,np.array(z,dtype=np.float64),np.array(j,dtype=np.int32),np.asarray(hn)
t0=clock()
tables={g:table(g) for g in range(2,13)}
build_ns=clock()-t0
def verify():
 for k in (Lattice,Structure,StructureMatcher):
  assert sha(Path(inspect.getfile(k)).read_bytes())==load(B/'parent/versions.json')[k.__name__]
 for g,(_,j,h,x,mat) in tables.items():
  diff=h[:,::-1]-np.linalg.inv(mat);diff-=np.round(diff)
  assert np.max(abs(diff))<1e-12
  assert len(mat)==sum(a*a*e for d in range(2,g+1) if g%d==0 for a in range(1,d+1) if d%a==0 for e in range(1,d//a+1) if d%(a*e)==0)
def scalar(op,fc,lens,g,box):
 z,j,*_=tables[g];tol=[.25/x for x in box];pts=fc.tolist();p=pts[0]
 diffs=[[u[i]-p[i]for i in range(3)]for u in pts[:lens[0]]]
 if op=='S':
  base=0
  for n in lens:
   group=pts[base:base+n];base+=n
   for x in group:
    keep=[diffs[0]]
    for diff in diffs[1:]:
     for y in group:
      for k in range(3):
       w=diff[k]-(y[k]-x[k]);w-=round(w)
       if w>2*tol[k]+EPS and abs(abs(w)-.5)>EPS:break
      else:keep.append(diff);break
    diffs=keep
    if len(diffs)==1 and max(tol)+EPS<1/g:return False
 def ok(row):
  if not any(row):return True
  for d in diffs:
   for k in range(3):
    w=row[k]-d[k]
    if abs(w-round(w))>tol[k]+EPS:break
   else:return True
  return False
 if op!='D':return any(ok(v)and ok(w)and ok(u)for v,w,u in z)
 i=0
 while i<len(z):
  end=j[i][0]
  if not ok(z[i][0]):i=end;continue
  while i<end:
   stop=j[i][1]
   if not ok(z[i][1]):i=stop;continue
   while i<stop:
    if ok(z[i][2]):return True
    i+=1
 return False
def args(op,fc,lens,g,box):
 _,_,h,j,_=tables[g]
 return ('STD'.index(op),fc.ctypes.data,len(fc),lens.ctypes.data,len(lens),g,box.ctypes.data,h.ctypes.data,j.ctypes.data,len(h))
def cpp(op,fc,lens,g,box,stat=None):
 return bool(kernel.solve(*args(op,fc,lens,g,box),None if stat is None else stat.ctypes.data))
def groups(s):
 sp=collections.defaultdict(list)
 for i,v in enumerate(s):sp[v.species_string].append(i)
 positions=sorted([sp[k] for k in sorted(sp)],key=len)
 return positions,math.gcd(*map(len,positions))
def ensure_array(s,lat,grp,op):
 allsites=grp if op=='S' else grp[:1]
 indices=list(itertools.chain.from_iterable(allsites))
 xyz=s.frac_coords[indices] if lat==s.lattice else lat.get_fractional_coords(s.cart_coords[indices])
 return np.ascontiguousarray(xyz,dtype=np.float64),[len(p) for p in allsites]
def evaluate(s,lat,z,grp,g,op,backend):
 fc,n=ensure_array(s,lat,grp,op)
 return cpp(op,fc,np.asarray(n,np.int32),g,z[13:16]) if backend=='C' else scalar(op,fc,n,g,z[13:16].tolist())
class Unit:
 def __init__(self,s,arm,m,c):
  op,backend,assembly=arm
  self.s=s;self.ready=None;self.n=len(s);self.lat=None;self.z=None
  assert s.is_ordered and all(s.lattice.pbc) and len(s)<=256
  grp,g=groups(s)
  if g>12:
   c['unsupported']+=1
   self.ready=prepare(m,{0:s})[0];self.n=len(self.ready);self.z=info(self.ready.lattice);return
  self.lat=s.lattice.get_niggli_reduced_lattice();self.z=info(self.lat)
  assert self.z is not None
  if assembly=='E':self.ensure(c)
  if g==1:c['coprime']+=1
  elif evaluate(s,self.lat,self.z,grp,g,op,backend):
   c['fallback']+=1;self.ready=self.ensure(c).get_primitive_structure()
   self.n=len(self.ready);self.z=info(self.ready.lattice)
   if self.n<len(s):c['shrunk']+=1
  else:c['pruned']+=1
 def ensure(self,c):
  if self.ready is None:
   c['built']+=1;self.ready=realized(self.s,self.lat)
  return self.ready
def build(s,arm,m,c):
 if arm.startswith('old'):return Record(s,arm[3],m,c)
 return Unit(s,arm,m,c)
def smallarm(name):return list(''.join(a)for a in itertools.product('STD','CP','EL')) if name in ('b14','b15') else ['SCL','TCL','DCL']
def run(arm,tasks,pts):
 m=freeze();m._get_reduced_istructure.cache_clear()
 stats=collections.Counter();details=[];values=[];out={};by=grouped(tasks)
 start=clock()
 for tag,batch in by.items():
  tick=clock();ids,pairs=unique(batch)
  st={i:build(pts[i],arm,m,stats) for i in ids}
  p=clock()
  for i,j in pairs:
   out[i,j]=int(cmp(m,st[i],st[j],stats));out[j,i]=int(cmp(m,st[j],st[i],stats))
  values.extend([(out[r['a'],r['b']],out[r['b'],r['a']])if r['a']!=r['b']else(1,1) for r in batch])
  q=clock();details.append((tag,p-tick,q-p))
 return clock()-start,details,values,stats
