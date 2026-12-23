import os,sys,ctypes as ct,struct,time,csv,hashlib
from pathlib import Path
sys.path.insert(0,os.environ['UP']+'/src')
tap=ct.CDLL(os.path.abspath('build/tap.so'),mode=ct.RTLD_GLOBAL)
from slices._vendor.gfnff.calculator import _lib
from slices.gfnff_helper import run_gfnff_helper
import numpy as np
ptrs=[]
for name in ['dsytrf_','dsytrs_','__gfnff_ini2_MOD_goedeckera']:
 f=getattr(_lib,name)
 assert ct.cast(f,ct.c_void_p).value!=ct.cast(getattr(tap,name),ct.c_void_p).value
 ptrs.append(f)
tap.origins.argtypes=[ct.c_void_p]*3;tap.origins(*ptrs)
P=Path(os.environ['P'])
mode=sys.argv[1]
root=P/'raw/profile' if mode=='dev' else Path('data')/mode
out=Path('raw')/mode;out.mkdir(exist_ok=True)
ref={r['id']:r['hashes'] for r in csv.DictReader(open(P/'raw/native_repeat.csv'))}
def sha(b):return hashlib.sha256(b).hexdigest()
def signature(d):
 return '/'.join(sha(np.asarray(d[k],'<f8').tobytes()) for k in ['blist','alist','vbond','vangl'])
log=open('results/capture_'+mode+'.csv','w')
writer=csv.writer(log);writer.writerow(['id','step','n','frag','total_ns','eeq_ns_incl_trace','factor_ns','solve_ns','a','b','nbf','target','ref'])
p=Path('build')/(mode+'.dat')
for f in sorted(root.glob('*.nbf')):
 s=f.read_text();t=time.perf_counter_ns();d=run_gfnff_helper(s);elapsed=time.perf_counter_ns()-t
 tap.dump_log(os.fsencode(p));sig=signature(d);ok=int(sig==ref[f.stem]) if f.stem in ref else -1
 with open(p,'rb') as fd:
  i=0
  while buf:=fd.read(32):
   n,m,tg,tf,ts=struct.unpack('iiqqq',buf);i+=1
   a=np.fromfile(fd,'<f8',m*m).reshape(m,m).T;b=np.fromfile(fd,'<f8',m);x=np.fromfile(fd,'<f8',m)
   assert np.array_equal(a,a.T) and n==int(s.split()[0]) and np.max(np.abs(a@x-b))<1e-8
   np.savez_compressed(out/(f.stem+f'_{i}.npz'),a=a,b=b,x=x,n=n)
   writer.writerow([f.stem,i,n,m-n,elapsed,tg,tf,ts,sha(a.tobytes()),sha(b.tobytes()),sha(s.encode()),sig,ok])
   log.flush()
   print(f.stem,i,n,m-n,len(np.unique(b[:n])),round(tf/1e6,2),round(elapsed/1e6),ok,flush=True)
 assert i>0
p.unlink()

