import ctypes as ct,os
from pathlib import Path
D=Path(os.environ['D'])
shim=ct.CDLL(str(D/'build'/os.environ.get('SHIM','rings.so')),mode=ct.RTLD_GLOBAL)
from bench import *
from slices._vendor.gfnff.calculator import _lib
from slices.gfnff_helper import run_gfnff_helper
sym='__gfnff_ini2_MOD_getring36'
assert ct.cast(getattr(_lib,sym),ct.c_void_p).value!=ct.cast(getattr(shim,sym),ct.c_void_p).value
shim.bind_reference.argtypes=[ct.c_void_p]
shim.bind_reference(getattr(_lib,sym));shim.begin_case.argtypes=[ct.c_int,ct.c_char_p];shim.finish_case.argtypes=[ct.c_void_p]
counts='ns calls fallback raw accepted scanned passes cutoff20 cutoff500 skip_distance repeat_nodes touched cached terminal'.split()
def begin(mode,path=None):shim.begin_case(mode,None if path is None else str(path).encode())
def finish():
 buf=np.zeros(14,dtype='u8');shim.finish_case(buf.ctypes.data)
 return {k:int(v) for k,v in zip(counts,buf)}
def signature(d):
 return tuple(digest(d[k]) for k in ['blist','alist','vbond','vangl'])
def batch(path):
 b=np.fromfile(path,np.int32);n,w,h=map(int,b[:3]);a=b[3:3+n];p=b[3+n:3+n+n*w].reshape(n,w);y=b[3+n+n*w:].reshape(-1,221)
 assert len(y)==n and (y[:,0]==np.arange(1,n+1)).all()
 return n,w,h,a,p,y
def capture():
 import pandas as pd
 refs=pd.read_csv('raw/native_repeat.csv').set_index('id')
 (D/'raw/abi').mkdir(exist_ok=True)
 with open('raw/direct.csv','w') as log:
  for f in sorted(Path('raw/profile').glob('*.nbf')):
   path=D/'raw/abi'/(f.stem+'.bin');x=f.read_text()
   begin(0,path);t=clock();r=run_gfnff_helper(x);dt=clock()-t
   c=finish();ok=int('/'.join(signature(r))==refs.loc[f.stem,'hashes'])
   print(f.stem,round(dt,4),c,ok,flush=True)
   assert c['calls'] and ok
   n,w,h,a,p,y=batch(path)
   record(log,dict(id=f.stem,helper_s=dt,**c,identical=ok,n=n,w=w,h=h,degmax=p[:,-1].max(),rings=y[:,-1].sum(),filled=(y[:,-1]==19).sum(),col20=(y[:,191]>0).sum()))
if __name__=='__main__':capture()
