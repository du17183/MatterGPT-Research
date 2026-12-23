"""Untimed serial replay of Stage 2 only. No reconstruction or proxy models."""
from imports import *
from serial46 import frozen
from reference65 import matcher,pair,THRESHOLD
from pymatgen.core import Structure
import csv
from objective_budget_validated import points
where=D/'raw/trial'; dest=D/'raw/serial';dest.mkdir(exist_ok=True)
dec=core.SLICES(relax_model='none');cache=Resident();m=matcher()
res=[];rows=[];eq=[]
for i,c in enumerate(read(D/'config/roster.json')):
 name=c['id'];d=dest/name;d.mkdir(exist_ok=True)
 x,opt=pickle.loads((where/(name+'.pkl')).read_bytes());sig=inputsign(x,opt)
 _,ref,v,states=solve(dec.func,x,opt,dec,'A0',None,d,name)
 save(d/'d01.json',ref);np.savez_compressed(d/'native.npz',**v);save(d/'events.json',states)
 h=frozen(dec,x,opt,'D01',d,cache,15000) if not (d/'strict.json').exists() else read(d/'strict.json')
 save(d/'strict.json',h)
 refs=dict(native=ref|dict(denied=0),hard=h)
 q=Kernel(Context(opt['args'],opt));lo,hi=np.array(opt['bounds']).T
 good=0;gg=0;sz=0;d0=len(x)
 for z,gn,vals in zip(v['x'],v['g'],np.array(v['objectives']).reshape(-1,d0+1),strict=True):
  st=steps(z,lo,hi,opt['epsilon']);y=q.evaluate(points(z,st,np.arange(d0)),'original')
  good+=int(np.count_nonzero(y.view('u8')==vals[1:].view('u8')))
  gg+=int(np.array_equal(((y-vals[0])/(st-z)).view('u8'),np.array(gn).view('u8')));sz+=len(y)
 eq.append(dict(id=name,d=d0,perturb_ok=good,perturb=sz,fg_ok=gg,fg=len(v['x'])))
 store={}
 for path in sorted(where.glob('*_'+name+'/receipt.json')):
  r=read(path);p,a=r['protocol'],r['arm'];t=r['stage2'][0]
  assert r['clean'] and r['gc'] and t['signature']==sig
  z=refs[p]
  ok={k:int(t[k]==z[k]) for k in 'physical fg denied states objective_sha x_end final_grad f_sha task warn nit'.split()}
  rows.append(dict(idx=r['idx'],id=name,arm=a,protocol=p,rep=r['rep'],**ok))
  store[p,a,r['rep']]=path.parent/'structures/0000.cif'
 for p in ['native','hard']:
  for r in range(3):
   a,b=store[p,'T',r],store[p,'B',r]
   ok,asym=pair(m,Structure.from_file(a),Structure.from_file(b))
   res.append(dict(id=name,protocol=p,rep=r,byte=int(a.read_bytes()==b.read_bytes()),match=int(ok),asym=int(asym)))
for n,v in [('perturb',eq),('state',rows),('match',res)]:
 with (D/'results'/('new_'+n+'.csv')).open('w') as ff:
  w=csv.DictWriter(ff,list(v[0]));w.writeheader();w.writerows(v)
 print(n,len(v),{k:sum(r[k] for r in v) for k in v[0] if isinstance(v[0][k],int)})
print(THRESHOLD)
