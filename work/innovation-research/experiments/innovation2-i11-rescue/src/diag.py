"""Bounded inspection of saved pre-relax structures. Does not create B3 requests."""
import sys,json,time,os,resource,faulthandler,hashlib,traceback
from pathlib import Path
B=Path(__file__).resolve().parents[1];E=B.parent;ref=B.parents[3]/'slices-inverse-generation'
pool=E/'innovation2-batch04/raw/live-formal-a-0-six/pool_000'
args=sys.argv.copy();idx=int(args[1]);mode=args[2] if len(args)>2 else 'observe'
name=f'{idx}-{mode}'
sys.path.insert(0,str(E/'innovation2-wave7/src'))
from prime_worker import GeometryContext,prime_geometry
from pipeline_adapter import Adapter
import tempfile
t0=time.monotonic()
fp=(B/f'raw/{name}.jsonl').open('x')
def emit(where,**kw):
 fp.write(json.dumps(dict(at=time.monotonic()-t0,where=where,kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,**kw),default=str)+'\n');fp.flush()
def main(tmp):
 a=Adapter(E/'GPU_RECON_4090',ref,tmp,'off')
 g=GeometryContext();prime_geometry(tmp,Path(a.fixed[0]),a.fixed[1:],g)
 d=g.geometry.original.DECODER
 from pymatgen.core import Structure
 import numpy as np
 from slices import relax_backends as r
 from nequip.integrations.ase import NequIPCalculator as calc
 q=pool/f'draw-{idx:03d}/before_relax.json';s=Structure.from_dict(json.loads(q.read_bytes()))
 vm=int(Path('/proc/self/statm').read_text().split()[0])*4096
 resource.setrlimit(resource.RLIMIT_AS,(vm+1750*2**20,vm+1750*2**20))
 emit('entry',vm=vm,pre_sha=hashlib.sha256(q.read_bytes()).hexdigest(),args=[d.steps,d.fmax],relax=repr(d.relaxer),lib=r.__file__)
 import inspect
 original=calc.atoms_to_data
 def trace(self,atoms):
  pos=atoms.get_positions();cell=np.array(atoms.cell)
  emit('atoms',n=len(pos),cell=cell.tolist(),volume=atoms.get_volume(),lo=pos.min(0).tolist(),hi=pos.max(0).tolist(),dets=np.linalg.svd(cell,compute_uv=False).tolist())
  data=original(self,atoms);emit('edges',edges=data['edge_index'].shape[-1])
  return data
 calc.atoms_to_data=trace
 pre=r.preoptimize
 def proc(structure,*a,**kw):
  emit('pre-start');out=pre(structure,*a,**kw);emit('pre-end',meta=out[1]);return out
 r.preoptimize=proc
 if mode not in ('observe','endpoint'):
  import probe_support
  probe_support.install(mode,emit,s,B)
 f=(B/f'logs/{name}.stack').open('w')
 faulthandler.dump_traceback_later(2.,repeat=True,file=f)
 try:
  result=d.relax(s);emit('done',no_final_energy=bool(np.isnan(result[1])),n=len(result[0]))
  if mode=='endpoint':
   from pymatgen.io.ase import AseAtomsAdaptor
   from ase.data import covalent_radii
   from ase.geometry import minkowski_reduce
   atoms=AseAtomsAdaptor.get_atoms(result[0]);rc,op=minkowski_reduce(atoms.cell);l=atoms.cell.array
   cut=float(max(min(atoms.cell.lengths())+1e-4,2.4*max(covalent_radii[atoms.numbers])))
   np.savez(B/f'raw/terminal_{idx}.npz',numbers=atoms.numbers,cell=l,positions=atoms.positions,cut=cut)
   (B/f'raw/terminal_{idx}.json').write_text(json.dumps(result[0].as_dict()))
   for key,cell in [('original',l),('reduced',np.asarray(rc))]:
    face=1/np.linalg.norm(np.linalg.pinv(cell).T,axis=1);bins=np.maximum((face/max(cut,3)).astype(int),1)
    d=np.ceil(max(cut,3)*bins/face).astype(int)
    entries=int(np.prod(2*d+1))*len(atoms)**2
    emit(key,face=face.tolist(),cond=float(np.linalg.cond(cell)),bins=bins.tolist(),cut=cut,search=d.tolist(),entries=entries,grid=int(np.prod(2*d+1)),gib5=entries*40/2**30,cell=cell.tolist(),det_u=round(np.linalg.det(op)))
   import ase.neighborlist
   emit('start-ase')
   if idx!=1:
    ii,jj,ds=ase.neighborlist.neighbor_list('ijd',atoms,cut,self_interaction=False)
    emit('ase',pairs=len(ds),mindist=ds.min())
   else:
    # Abort before concatenation or substantial growth. Observe the actual package first.
    import inspect
    f=ase.neighborlist.primitive_neighbor_list
    lines,offset=inspect.getsourcelines(f)
    line=offset+next(k for k,x in enumerate(lines) if 'first_at_neightuple_nn +=' in x)
    class ObservationComplete(BaseException):pass
    def trace(frame,event,arg):
     if frame.f_code is not f.__code__:return None
     if event=='line' and frame.f_lineno==line:
      obj=frame.f_locals;blocks=len(obj['first_at_neightuple_nn'])
      if blocks in (0,100,1000,3000,6000,10000):
       keys=['first_at_neightuple_nn','secnd_at_neightuple_nn','cell_shift_vector_x_n','cell_shift_vector_y_n','cell_shift_vector_z_n']
       emit('allocation',blocks=blocks,payload=sum(v.nbytes for name in keys for v in obj[name]),src=f.__code__.co_filename,line=line)
       if blocks>=10000:raise ObservationComplete()
     return trace
    sys.settrace(trace)
    try:ase.neighborlist.neighbor_list('ijd',atoms,cut,self_interaction=False)
    except ObservationComplete:emit('interrupted-safely')
    finally:sys.settrace(None)
 except BaseException as e:
  emit('raised',what=str(e)[:700],type=type(e).__name__,stack=traceback.format_exc()[-2200:])
 finally:faulthandler.cancel_dump_traceback_later()
with tempfile.TemporaryDirectory(dir=B/'raw') as tmp:main(Path(tmp))
