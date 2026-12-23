"""One explicit-asset P96 reference/B3 reconstruction, with exact stage trace audit."""
from argparse import ArgumentParser
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
from frozen_generation import stage_dirs,sha

S_SHA='19ace91e7fc1a2eaf457628db25b32935948b5fe29ea28f516e81bf531660c0b'
L_SHA='d5471e528161b67b74391917e190aefcac87b4dc8650eb7b2af4ec56aa6bd04e'


def run(repo,upstream,source,force_s,force_l,root):
    assert not os.environ.get('CUDA_VISIBLE_DEVICES')
    assert sha(force_s)==S_SHA and sha(force_l)==L_SHA
    root.mkdir(exist_ok=False)
    os.environ.update(SLICES_DEVICE='cpu',HF_HUB_OFFLINE='1',
        SLICES_NEQUIP_MODEL_S=str(force_s),SLICES_NEQUIP_MODEL_L=str(force_l),
        SLICES_MODEL_CACHE=str(root/'nequip'))
    proj,e=stage_dirs(repo,upstream)
    f=next(e.glob('P401_P406_*'))
    reducer=next(e.glob('P348_P352_*'))
    paths=[f/'src',f/'P403_physical_evaluation_budget']
    early=repo/'archive/early/20261121_compute-1_sli2cry_p6/src'
    paths.extend([early,reducer/'src'])
    for phase in ('343_P347','338_P342','314_P337'):
        paths.append(next(e.glob('P'+phase+'_*'))/'src')
    sys.path[:0]=list(map(str,paths))
    (reducer/'build').mkdir(exist_ok=True)
    so=reducer/'build/batch_reduce.so'
    if not so.is_file():
        subprocess.run(['gcc','-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off',
           reducer/'src/batch_reduce.c','-o',so],check=True,timeout=60)
    ordered=next(e.glob('P314_P337_*'))
    (ordered/'build').mkdir(exist_ok=True)
    dyn=ordered/'build/ordered_stage2.so'
    if not dyn.is_file():
        subprocess.run(['gcc','-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off',
                        ordered/'src/ordered_stage2.c','-o',dyn],check=True,timeout=60)
    from slices import core
    from reconstruction_backend import ReconstructionBackend,CpuGeometry
    from objective_budget_validated import run_fit
    from pymatgen.core import Structure

    cases=[x for x in json.loads(source.read_text()) if x['status']=='EOS' and x['native_parse']]
    if not cases:
        raise RuntimeError('no model-generated normalized native SLICES in the smoke input')
    # Fixed auditable selection for the technical smoke only.
    case=min(cases,key=lambda row:(row['forward'],row['seed']))
    stats=[]
    e=ReconstructionBackend(root)
    e.geometry=CpuGeometry(root,e.config)
    decoder=e.geometry.original.DECODER
    base=core.fmin_l_bfgs_b
    for method in ('serial','original','hard_serial','hard_original'):
        p=root/method;p.mkdir()
        stage=[]
        def bridge(fn,x,**opts):
            method_tag=method if method.startswith('hard_') else 'native_'+method
            a,b,c,r=run_fit(fn,x,opts,decoder,method_tag,base,'P444-smoke',p,True,len(stage))
            stage.append(r)
            if r['failure'] is not None:
                raise RuntimeError(r['failure'])
            return a,b,c
        try:
            core.fmin_l_bfgs_b=bridge
            r=e.reconstruct(case['slices'],seed=case['reconstruction_seed'],index=0,folder=p,required_eos=True)
        finally:
            core.fmin_l_bfgs_b=base
        cif=r.get('cif')
        parsed=None
        if cif:
            st=Structure.from_file(cif)
            parsed=dict(atoms=len(st),volume=st.volume,composition=st.composition.reduced_formula)
            assert st.volume>0 and len(st)>0
        stats.append(dict(method=method,result=r,chosen_training_seed=case['seed'],optimizer=stage,
                          cif_sha256=sha(Path(cif)) if cif else None,parsed=parsed))
        (root/'receipt.json').write_text(json.dumps(stats,indent=2,default=lambda x:x.tolist())+'\n')
        print(method,r['status'],bool(cif),len(stage),flush=True)
    summary=[]
    for a,b in ((stats[0],stats[1]),(stats[2],stats[3])):
        la,lb=a['optimizer'],b['optimizer']
        same=all(x['trace_sha']==y['trace_sha'] and x['grad_trace_sha']==y['grad_trace_sha'] for x,y in zip(la,lb))
        budget=all(x['physical_scalar_evaluations']==y['physical_scalar_evaluations'] for x,y in zip(la,lb))
        summary.append(dict(a=a['method'],b=b['method'],trace_equal=bool(la) and len(la)==len(lb) and same,
                            same_physical_count=bool(la) and budget,cif_equal=bool(a['cif_sha256']) and a['cif_sha256']==b['cif_sha256']))
    (root/'parity.json').write_text(json.dumps(summary,indent=2)+'\n')


if __name__=='__main__':
    a=ArgumentParser()
    for k in ('repo','upstream','generation','force_s','force_l','output'):
        a.add_argument(k,type=Path)
    p=a.parse_args()
    run(p.repo,p.upstream,p.generation,p.force_s,p.force_l,p.output)
