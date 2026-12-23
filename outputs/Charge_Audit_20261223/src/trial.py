import sys,os,random,ctypes as ct,time,csv,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ['UP']+'/src')
tap=ct.CDLL(os.path.abspath('build/cpu.so'),mode=ct.RTLD_GLOBAL)
from slices._vendor.gfnff.calculator import _lib
from slices.gfnff_helper import run_gfnff_helper
import numpy as np
ptrs=[]
for name in ['dsytrf_','dsytrs_','__gfnff_ini2_MOD_goedeckera','__gfnff_ini2_MOD_qheavy']:
 f=getattr(_lib,name);assert ct.cast(f,ct.c_void_p).value!=ct.cast(getattr(tap,name),ct.c_void_p).value
 ptrs.append(f)
tap.origins.argtypes=[ct.c_void_p]*4;tap.origins(*ptrs);tap.finish.argtypes=[ct.c_void_p]
def sha(b):return hashlib.sha256(b).hexdigest()
def sig(d):return '/'.join(sha(np.asarray(d[k],'<f8').tobytes()) for k in ['blist','alist','vbond','vangl'])
mode=sys.argv[1];slot=int(sys.argv[2]);workers=int(sys.argv[3]);reps=int(sys.argv[4])
root=Path('data')/mode if mode!='dev' else Path(os.environ['P'])/'raw/profile'
refs={r['id']:r for r in csv.DictReader(open('results/capture_'+mode+'.csv'))}
items=sorted(refs.keys());random.Random(397711).shuffle(items)
buf=np.zeros(11,dtype='i8')
def run(s,i):
 start=time.perf_counter_ns()
 tap.begin(i);d=run_gfnff_helper(s);tap.finish(buf.ctypes.data)
 return time.perf_counter_ns()-start,sig(d)
with open(f'raw/times_{mode}_{slot}.csv','w') as log:
 w=csv.writer(log);w.writerow('id slot core rep order arm wall_ns calls pi hits fallback h_hits tf_hit tf_run ts_hit ts_run charge_ns heavy_ns ok hash'.split())
 # Identical warm-up on a development input in every process
 warm=(Path(os.environ['P'])/'raw/profile/JVASP-115354.nbf').read_text()
 for i in range(4):run(warm,i)
 for rep in range(reps):
  order=items[slot::workers];rng=random.Random(741852+rep*33+slot);rng.shuffle(order)
  for k,uid in enumerate(order):
   s=(root/(uid+'.nbf')).read_text();row=refs[uid];assert sha(s.encode())==row['nbf']
   arms=list(range(4));rng.shuffle(arms)
   for j,i in enumerate(arms):
    dt,h=run(s,i);ok=int(h==row['target'])
    w.writerow([uid,slot,min(os.sched_getaffinity(0)),rep,j,'NLSZ'[i],dt,*buf,ok,h]);log.flush()
    assert ok and buf[0]==int(row['step']) and buf[1]==max(0,buf[0]-2)
   print(uid,rep,k,flush=True)

