import os, sys, json, hashlib, pickle, time
from pathlib import Path
from time import perf_counter as clock
START=clock()
HOME=Path(__file__).resolve().parents[1]
EXPS=HOME.parent
REF=HOME.parents[3]/'slices-inverse-generation'
ARCH=REF/'archive/project/experiments'
UP=REF/'local_runs/run-fetch-resumed/assets/SLICES-v4.0.2'
DATA=REF/'recovery_assets/restored/experiments'
P410=next(DATA.glob('P407_*'))
P406=next(DATA.glob('P401_*'))
CFG=HOME/'config'
RAW=HOME/'raw'
assert os.environ['CUDA_VISIBLE_DEVICES']==''
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def save(p,value):
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(json.dumps(value,ensure_ascii=False,default=lambda x:x.tolist() if hasattr(x,'tolist') else str(x),allow_nan=False,indent=2)+'\n')
sys.path.insert(0,str(next(ARCH.glob('P443_*/scripts'))))
from frozen_generation import stage_dirs
from frozen_physics import S_SHA,L_SHA
_,e=stage_dirs(REF,UP)
f=next(ARCH.glob('P401_P406_*'))
reducer=next(ARCH.glob('P348_P352_*'))
early=REF/'archive/early/20261121_compute-1_sli2cry_p6/src'
paths=[f/'src',f/'P403_physical_evaluation_budget',early,reducer/'src']
for phase in ('343_P347','338_P342','314_P337','65'):
    paths.append(next(e.glob('P'+phase+'_*'))/'src')
sys.path[:0]=list(map(str,paths))
for tag,h in [('S',S_SHA),('L',L_SHA)]:
    path=next((P410/'runtime/nequip').glob(f'NequIP-OAM-{tag}-*.pth'))
    os.environ['SLICES_NEQUIP_MODEL_'+tag]=str(path)
os.environ['SLICES_MODEL_CACHE']=str(HOME/'env/nequip')
from slices import core
from reconstruction_backend import ReconstructionBackend,CpuGeometry
from objective_budget_validated import run_fit,steps
from kernel import Kernel
from study import Context,digest
from scipy.optimize import _lbfgsb,_lbfgsb_py
import scipy,numpy as np
SOLVER=core.fmin_l_bfgs_b
def start(folder):
    folder.mkdir(exist_ok=True,parents=True)
    b=ReconstructionBackend(folder)
    b.geometry=CpuGeometry(folder,b.config)
    import torch
    assert torch.version.cuda is None and not torch.cuda.is_initialized()
    return b
def execute(b,row,d,hook):
    d.mkdir(exist_ok=True,parents=True)
    core.fmin_l_bfgs_b=hook
    cwd=Path.cwd()
    try:return b.reconstruct(row['raw'],seed=row['seed'],index=0,folder=d,required_eos=True)
    finally:
        core.fmin_l_bfgs_b=SOLVER
        os.chdir(cwd)
def inputsign(x,opt):
    c=Context(opt['args'],opt)
    fields={k:digest(getattr(c,k)) for k in ('i','j','pairs','targ','weights','cut','sig','bsig','U','c0','M','L','P','kc','ku')}
    return dict(d=len(x),e=len(c.U),n=c.n,m=len(c.i),pairs=len(c.pairs),x0=digest(x),bounds=digest(opt['bounds']),
         target=digest(opt['args'][2]),geometry=fields,opts={k:v for k,v in opt.items() if k not in ('args','bounds')})
def capture(b,row,d):
    result={}
    class Captured(BaseException):pass
    def hook(fn,x,**opt):
        result.update(inputsign(x,opt))
        result.update(case=row['id'],input_sha=sha(row['raw'].encode()))
        (d/'input.pkl').write_bytes(pickle.dumps((x,opt),protocol=5))
        raise Captured
    try:r=execute(b,row,d,hook)
    except Captured:
        save(d/'identity.json',result)
        return result
    save(d/'not_eligible.json',r)
    return None
if __name__=='__main__':
    import threadpoolctl
    stage=RAW/'check'/sys.argv[1]
    b=start(stage/'init')
    print('ready',sys.version,scipy.__version__,np.__version__,clock()-START,flush=True)
    cases=read(P410/'manifests/boundary_jobs.json')+read(P406/'manifests/development.json')[:4]
    for i,row in enumerate(cases):
        sig=capture(b,row,stage/str(i))
        print(row['id'],sig and sig['d'],flush=True)
    save(stage/'libs.json',threadpoolctl.threadpool_info())
