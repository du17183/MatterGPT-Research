"""Rebuild frozen shipped source/summaries in a clone-root and new output directory."""
import argparse
import csv
import ctypes as ct
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

def loader(name,p):
    spec=importlib.util.spec_from_file_location(name,p)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def steps(log,env,work,command):
    print('$',' '.join(map(str,command)),flush=True)
    with log.open('w') as f:
        r=subprocess.run(list(map(str,command)),cwd=work,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=180)
    return dict(returncode=r.returncode,log=log.name,command=str(command[-1]))


def ordered_c(root,output):
    import numpy as np
    sub='archive/project/experiments/P348_P352_structure_aware_differentiation/src/batch_reduce.c'
    code=output/'frozen_batch_reduce.c'
    code.write_bytes(subprocess.check_output(['git','-C',root,'show','HEAD:'+sub]))
    binary=output/'batch_reduce.so'
    cmd=['gcc','-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off',
         str(code),'-o',str(binary)]
    subprocess.run(cmd,check=True,timeout=60)
    dll=ct.CDLL(str(binary));fn=dll.reduce_many
    fn.restype=None
    fn.argtypes=[ct.c_size_t]*3+[ct.c_void_p]*8+[ct.c_double,ct.c_double,ct.c_void_p]
    # Frozen objective's C call shape. Compare batched vs the original order
    # on actual C calls, with both contact and repulsive terms exercised.
    grams=np.ascontiguousarray([[.8,1.2,1e-11],[1.,.95,.7],[.5,1.65,.77],[.75,.9,1.0000001]],dtype=np.float64)
    dist=np.ascontiguousarray([[1.,3.],[.75,4.],[2.,.85],[1.25,.95]],dtype=np.float64)
    weights=np.array([1.,.5,1.])
    target=np.array([1.2,.8,.9])
    sig=np.array([.5,0.,.6])
    diag=np.array([1,0,1],dtype=np.uint8)
    cuts=np.array([1.5,2.5]);widths=np.array([.4,.8])
    combo=(weights,target,sig,diag,cuts,widths)
    def invoke(a,b):
        o=np.zeros(len(a),dtype=np.float64)
        fn(len(a),a.shape[1],b.shape[1],a.ctypes.data,b.ctypes.data,
           *(x.ctypes.data for x in combo),.4,.2,o.ctypes.data)
        return o
    whole=invoke(grams,dist)
    scalar=np.concatenate([invoke(grams[i:i+1],dist[i:i+1]) for i in range(len(grams))])
    tiled=np.concatenate([invoke(grams[:2],dist[:2]),invoke(grams[2:],dist[2:])])
    assert np.isfinite(whole).all() and np.array_equal(whole.view('u8'),scalar.view('u8'))
    assert np.array_equal(whole.view('u8'),tiled.view('u8'))
    gp=(whole[1:]-whole[0])/1e-7
    ref=(scalar[1:]-scalar[0])/1e-7
    assert np.array_equal(gp.view('u8'),ref.view('u8'))
    return dict(rows=len(whole),scalar_objective_bitwise=True,tiled_objective_bitwise=True,
                finite_difference_bitwise=True,compiler=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0],
                source_sha256=sha(code),so_sha256=sha(binary))


def table_render(p410,work):
    import ast
    src=p410/'src/deliver.py'
    tree=ast.parse(src.read_bytes())
    names=('report','make_md','table_doc')
    funcs=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names]
    assert len(funcs)==3
    dest=work/'regenerated_tables'
    dest.mkdir()
    root=Path(work)
    def write_csv(path,data):
        with path.open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]))
            w.writeheader();w.writerows(data)
    scope=dict(TABLES=dest,table=write_csv)
    exec(compile(ast.Module(body=funcs,type_ignores=[]),str(src),'exec'),scope)
    result=[]
    for file in sorted((p410/'tables').glob('Table_*.csv')):
        with file.open() as f:
            reader=csv.DictReader(f)
            data=list(reader);heads=reader.fieldnames
        assert data and all(len(row)==len(heads) for row in data)
        raw_md=file.with_suffix('.md')
        raw_tex=file.with_suffix('.tex')
        title=raw_md.read_text().splitlines()[0].removeprefix('## ')
        source=raw_md.read_text().split('\n\n')[-1].strip()
        scope['table_doc'](int(file.stem[-2:]),title,data,heads,source)
        now=dest/file.name
        assert list(csv.reader(now.read_text().splitlines()))==list(csv.reader(file.read_text().splitlines()))
        result.append(dict(table=file.stem,rows=len(data),csv_sha256=sha(file),regenerated_csv_sha256=sha(now),
            md_sha256=sha(raw_md),regenerated_md_sha256=sha(now.with_suffix('.md')),
            tex_sha256=sha(raw_tex),regenerated_tex_sha256=sha(now.with_suffix('.tex'))))
    assert len(result)==15
    return result

def main(repo,out):
    out.mkdir(parents=True,exist_ok=False)
    env=os.environ.copy()
    env.update(CUDA_VISIBLE_DEVICES='',NVIDIA_VISIBLE_DEVICES='',PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',
        OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',
        MPLCONFIGDIR=str(out/'mpl'),XDG_CACHE_HOME=str(out/'cache'))
    env.pop('PYTHONPATH',None)
    python=sys.executable
    e=repo/'archive/project/experiments'
    p406=next(e.glob('P401_P406_*'))
    p410=next(e.glob('P407_P410_*'))
    o406=out/'P406';o406.mkdir()
    for folder in ('src','P403_physical_evaluation_budget'):
        shutil.copytree(p406/folder,o406/folder)
    (o406/'raw').mkdir()
    o410=out/'P410'
    shutil.copytree(p410,o410,ignore=shutil.ignore_patterns('figures'))
    (o410/'figures').mkdir()
    env406=env|dict(PYTHONPATH=os.pathsep.join(map(str,(o406/'src',o406/'P403_physical_evaluation_budget'))))
    result=dict(commit=subprocess.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip(),
                python=sys.version,operations={})
    result['operations']['c2_d4_unit']=steps(out/'c2_d4_unit.log',env,repo,[python,'-B','tests/test_cpu.py'])
    result['operations']['p115']=steps(out/'p115_replay.log',env,repo,[python,'-B','scripts/replay_p115.py'])
    result['operations']['b3_budget']=steps(out/'b3_budget.log',env406,o406,[python,'-B','src/budget_tests.py'])
    result['operations']['p410_figures']=steps(out/'p410_figures.log',env,o410,[python,'-B','src/figures.py'])
    try:
        result['ordered_fp64']=ordered_c(repo,out)
    except Exception as exc:
        result['ordered_fp64']={'error':repr(exc)}
    p96=next(e.glob('P96_component_aware*'))
    checks={}
    for p in sorted((p96/'src').glob('*.py')):
        compile(p.read_bytes(),p.name,'exec')
        checks[p.name]=sha(p)
    status=loader('p444_public_p96_status',p96/'src/status_contract.py')
    result['p96_static']=dict(source_count=len(checks),source_sha256=checks,states=list(status.__dict__.keys())[-8:])
    result['p410_tables']=table_render(p410,out)
    local={p.name:sha(p) for p in (p410/'figures').glob('Fig*.csv')}
    draft={p.name:sha(p) for p in (o410/'figures').glob('Fig*.csv')}
    result['p410_figure_source_csv']=dict(archive_files=len(local),match=sum(draft.get(x)==h for x,h in local.items()),
        changed=[n for n,h in local.items() if h!=draft.get(n)],outputs_written=len(list((o410/'figures').glob('Fig*.pdf'))))
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print({k:v['returncode'] for k,v in result['operations'].items()})
    print(result['ordered_fp64'])


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('repo',type=Path);ap.add_argument('output',type=Path)
    args=ap.parse_args()
    main(args.repo,args.output)
