from solver import *
from slices._vendor.gfnff.calculator import _lib
from slices import relax_backends as rb
import gc,traceback
from collections import Counter
old=Path(os.environ['OLD'])
roster=read(old/'config/roster.json')
refs={(r['arm'],r['protocol'],r['id']):r for r in csv.DictReader(open(old/'raw/new.csv')) if r['rep']=='0'}
root=D0/'raw/profile';root.mkdir()
t=clock();b=start(root/'init');dec=b.geometry.original.DECODER;cache=Shared()
save(root/'startup.json',dict(wall=clock()-t,threads=threadpool_info(),cpu=sorted(os.sched_getaffinity(0)),core=core.__file__))
calls=Counter();cost=Counter()
def measure(k,fn):
 def wrap(*args,**kw):
  t=clock()
  try:return fn(*args,**kw)
  finally:
   cost[k]+=clock()-t;calls[k]+=1
 return wrap
def tap(o,k,l):setattr(o,k,measure(l,getattr(o,k)))
tap(core.SLICES,'get_inner_p_target','gfn')
tap(core.SLICES,'get_nbf_blist','nbf')
tap(_lib,'c_gfnff_calculator_init_nbf_param','native')
tap(rb.NequIPRelaxer,'relax','relax')
tap(rb,'_optimize','optimize')
tap(rb,'preoptimize','preopt')
current=[]
def capture(nbf,*args,**kw):
 current.append(nbf)
 return helper(nbf,*args,**kw)
helper=core.run_gfnff_helper
core.run_gfnff_helper=measure('helper',capture)
def model(calc,prefix):
 tap(calc,'calculate',prefix+'calc');tap(calc,'call_model',prefix+'model')
 tap(calc,'atoms_to_data',prefix+'graph')
 calc.transforms=[measure(prefix+'neighbor',f) if 'Neighbor' in type(f).__name__ else f for f in calc.transforms]
model(dec.relaxer.relax_calc,'S')
if hasattr(dec.relaxer.energy_calc,'call_model'):model(dec.relaxer.energy_calc,'L')
else:print('energy_calc',type(dec.relaxer.energy_calc).__name__)
rng=random.Random(229725)
tags='nbf native helper gfn preopt Smodel Sgraph Sneighbor Scalc Lmodel Lgraph Lneighbor Lcalc relax optimize solve'.split()
with open(D0/'raw/meter.csv','w') as f:
 for rep in range(3):
  ix=list(range(len(roster)));rng.shuffle(ix)
  for i in ix:
   row=roster[i];name=row['id']
   arms=[('QY','native'),('QY','hard')]+([('B','native')] if rep==0 else [])
   rng.shuffle(arms)
   for a,pr in arms:
    folder=root/f"{rep}_{name}_{a}_{pr}";folder.mkdir()
    calls.clear();cost.clear();current.clear();fits=[]
    def hook(fn,x,**opt):
     sig=inputsign(x,opt);pkl=pickle.dumps((x,opt),protocol=5)
     ans,h=measure('solve',direct)(a,pr,dec,x,opt,cache,folder,name)
     fits.append(h|dict(signature=sig))
     return ans
    t=clock();u=process_time()
    try:r=execute(b,row,folder,hook)
    except Exception:r=dict(status='ERROR',reason=traceback.format_exc())
    cpu=process_time()-u;wall=clock()-t
    ref=refs[a,pr,name]
    cif=folder/'structures/0000.cif'
    samec=int(cif.exists() and sha(cif.read_bytes())==ref['cif'])
    same=int(len(fits)==1 and all(str(fits[0][k])==ref[k] for k in ['states','objective_sha','x_end','final_grad','f_sha','task']))
    if current:(root/(name+'.nbf')).write_text(current[0])
    record(f,dict(id=name,seed=row['seed'],band=row['band'],rep=rep,arm=a,protocol=pr,status=r['status'],wall=wall,cpu=cpu,samec=samec,same=same)|{k:cost[k] for k in tags}|{k+'_n':calls[k] for k in tags})
    f.flush()
    save(folder/'receipt.json',dict(result=r,wall=wall,cost=cost,calls=calls,fits=fits))
    print(rep,name,a,pr,r['status'],samec,same,*(round(i,4) for i in [wall,cost['gfn'],cost['native'],cost['relax'],cost['Smodel'],cost['Sneighbor']]),flush=True)
    assert gc.isenabled() and cache.clean()
