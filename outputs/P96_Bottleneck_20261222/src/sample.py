from bench import *
import ctypes as ct,bisect,subprocess
from slices.gfnff_helper import run_gfnff_helper
lib=ct.CDLL('build/pc.so');lib.get_tick.restype=ct.c_char_p
path=next((Path(os.environ['CORE'])/'_vendor/gfnff').glob('libgfnff.so*'))
sym=[]
for t in subprocess.check_output(['nm','-D','-S','--defined-only',str(path)],text=True).splitlines():
 l=t.split()
 if len(l)==4 and l[2] in ('T','t','W'):sym.append((int(l[0],16),int(l[1],16),l[3]))
sym.sort();save(Path('results/functions.json'),sym)
def target(d):
 return tuple(digest(d[k]) for k in ['blist','alist','vbond','vangl'])
inp={f.stem:f.read_text() for f in sorted(Path('raw/profile').glob('*.nbf'))}
assert len(inp)==18
with open('raw/native_ticks.csv','w') as log,open('raw/native_repeat.csv','w') as ev:
 for name,nbf in inp.items():
  t=clock();d=run_gfnff_helper(nbf);dt=clock()-t
  assert lib.begin_sampling()==0
  r=run_gfnff_helper(nbf);n=lib.finish_sampling()
  record(ev,dict(id=name,n=int(nbf.split()[0]),seconds=dt,ticks=n,identical=int(target(d)==target(r)),bonds=len(d['blist']),angles=len(d['alist']),hashes='/'.join(target(d))))
  for i in range(n):
   off=ct.c_size_t(0);obj=Path(lib.get_tick(i,ct.byref(off)).decode()).name;addr=off.value
   fun='other';loc=-1
   if obj==path.name:
    j=bisect.bisect_right(sym,(addr,1<<30,''))-1
    if j>=0 and 0<=addr-sym[j][0]<sym[j][1]:fun=sym[j][2];loc=addr-sym[j][0]
   record(log,dict(id=name,tick=i,lib=obj,offset=addr if obj==path.name else -1,fn=fun,local=loc))
  print(name,round(dt,3),n,flush=True);log.flush();ev.flush()
