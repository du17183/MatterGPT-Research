"""Run the authentic CPU MatterGPT+C2 model on public request tapes.

The adapter uses dense autoregression and the frozen C2 legal mask. It is a
functional smoke test, separate from the archived B2/KV and GPU timing protocol.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

UPSTREAM='94ef8e079b69c37138159805e3c701b8df87a5d7'
VOCAB_SHA='55027afe9651cf41aa0736e58649a942cd8147cde0ebe054c00b05650a281001'
MODEL_SHA='706e9651c0bf704d001d508593deec5cb0b85416605f2553738e3bf7745464cc'

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for data in iter(lambda:f.read(2**20),b''):
            h.update(data)
    return h.hexdigest()


def stage_dirs(repo,upstream):
    project=repo/'archive/project'
    e=project/'experiments'
    dirs=[upstream/'src',project/'p15_20261122/src']
    for num in ('30','96','95','75','74','53','73','348_P352'):
        dirs.append(next(e.glob(f'P{num}_*'))/'src')
    sys.path[:0]=list(map(str,dirs))
    return project,e


def sentences(code,name):
    """Use only the existing pure function, skipping historical CLI imports."""
    root=ast.parse(code.read_bytes())
    return next(x for x in root.body if getattr(x,'name',None)==name)


def main(repo,upstream,weights,output):
    import subprocess
    assert subprocess.check_output(['git','-C',upstream,'rev-parse','HEAD'],text=True).strip()==UPSTREAM
    project,e=stage_dirs(repo,upstream)
    import numpy as np
    import torch
    from constraints import Grammar
    from mask30 import Masks, Prefix
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    assert torch.__version__ == '2.9.0+cu128' and torch.cuda.is_available()
    device = torch.device('cuda:0')
    torch.set_float32_matmul_precision('highest')
    assert torch.equal((torch.ones(4, device=device) + 1).cpu(), torch.full((4,), 2.0))
    print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name(device), torch.cuda.is_bf16_supported(), flush=True)
    tokenizer=next(e.glob('P100_*/manifests/vocabulary.json'))
    model_path=upstream/'MatterGPT/1_train_generate/model.py'
    assert sha(tokenizer)==VOCAB_SHA and sha(model_path)==MODEL_SHA
    vocab=json.loads(tokenizer.read_bytes())
    assert len(vocab)==183
    g=Grammar(vocab)
    spec=importlib.util.spec_from_file_location('rebuild_original_mattergpt',model_path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    s115=project/'p15_20261122/src/infer.py'
    b107=next((item for item in subprocess.check_output(['git','-C',repo,'ls-tree','--name-only',
         'HEAD:archive/project/experiments'],text=True).splitlines() if item.startswith('P107_')))
    head='HEAD:archive/project/experiments/'+b107+'/src/'
    def archived_function(file,name):
        body=subprocess.check_output(['git','-C',repo,'show',head+file])
        return next(node for node in ast.parse(body).body if getattr(node,'name',None)==name)
    fns=[sentences(s115,'filtered'),archived_function('benchmark.py','draw'),
         archived_function('request_state_manager.py','stream')]
    scope=dict(torch=torch,softmax=torch.softmax,hashlib=hashlib,WINDOW=415)
    exec(compile(ast.Module(body=fns,type_ignores=[]),'frozen_sampling_functions','exec'),scope)
    systems=('triclinic','monoclinic','orthorhombic','tetragonal','trigonal','hexagonal','cubic')
    info=json.loads(next(e.glob('P116_*/manifests/experiment_lock.json')).read_bytes())
    requests=json.loads(next(e.glob('P116_*/manifests/pilot_requests.json')).read_bytes())
    out=[]
    for spec in info['models']:
        seed=spec['training_seed']; file=weights/f'mattergpt-p115-mle-seed{seed}-step2000.pt'
        assert sha(file)==spec['sha256']
        checkpoint=torch.load(file,map_location='cpu',weights_only=True)
        assert (checkpoint['seed'],checkpoint['arm'],checkpoint['step'])==(seed,'MLE',2000)
        conf=m.MatterGPTConfig(vocab_size=183,block_size=415,n_layer=8,n_head=8,n_embd=512,sym_dim=7,num_props=1)
        model=m.MatterGPT(conf)
        state=checkpoint['model']
        assert all(k.startswith('base.') for k in state)
        model.load_state_dict({k.removeprefix('base.'):v for k,v in state.items()},strict=True)
        model.eval().to(device)
        first = next(r for r in requests if r['training_seed'] == seed)
        jobs = [r for r in requests if r['training_seed'] == seed and r['target_id'] == first['target_id'] and r['sampling_seed'] == first['sampling_seed']]
        assert len(jobs) == 8
        for spec in jobs if seed == 9301 else [first]:
            torch.cuda.reset_peak_memory_stats(device)
            torch.cuda.synchronize(device)
            started = time.perf_counter()
            s=Prefix(g); masks=Masks(g)
            seq=[vocab['>']]
            for token in spec['prompt']:
                assert token in masks.allowed_ids(s,415-len(seq)+1)
                s.append(g.itos[token]);seq.append(token)
            assert s.phase=='second'
            p=torch.tensor([[spec['condition']['formation_energy_per_atom']]],dtype=torch.float32,device=device)
            sym=torch.eye(len(systems),device=device)[[systems.index(spec['target_system'])]]
            uniforms=scope['stream'](spec)
            assert hashlib.sha256(uniforms.astype('<f8').tobytes()).hexdigest()==spec['tape_sha256']
            eos=vocab['<']; forward=0; status='LENGTH_LIMIT'; first_digest=None
            with torch.inference_mode():
                while len(seq)<=415:
                    logits=model(torch.tensor([seq],dtype=torch.long,device=device),prop=p,sym=sym)[0][:,-1,:]
                    forward+=1
                    assert logits.shape==(1,183) and torch.isfinite(logits).all()
                    if first_digest is None:
                        first_digest=hashlib.sha256(logits.cpu().numpy().tobytes()).hexdigest()
                    legal=masks.allowed_ids(s,415-len(seq)+1)
                    if not legal:
                        status='DEAD_END';break
                    z=torch.full_like(logits,-torch.inf)
                    z[:,list(legal)]=logits[:,list(legal)]
                    z=scope['filtered'](z/.9,50,.9)
                    prob=torch.softmax(z,dim=-1)
                    nxt=scope['draw'](prob,torch.as_tensor([uniforms[len(seq)-1]],dtype=torch.float64,device=device))[0].item()
                    assert nxt in legal
                    if nxt==eos:
                        status='EOS';break
                    s.append(g.itos[nxt]);seq.append(nxt)
            raw=' '.join(g.itos[i] for i in seq[1:])
            torch.cuda.synchronize(device)
            out.append(dict(device=str(device),request_id=spec['request_id'],sampling_seed=spec['sampling_seed'],draw=spec['draw_index'],target_id=spec['target_id'],condition=spec['condition'],wall_s=time.perf_counter()-started,peak_gpu_bytes=torch.cuda.max_memory_allocated(device),seed=seed,strict_checkpoint_load=True,checkpoint_sha=sha(file),tape_sha=spec['tape_sha256'],
                 status=status,slices=raw,token_ids=seq[1:],forward=forward,native_parse=g.native(raw),
                 reconstruction_seed=spec['reconstruction_seed'],first_logits_sha=first_digest))
            print(seed,status,forward,out[-1]['native_parse'],flush=True)
            # CPU staging evidence remains readable if a later arm stops.
            output.write_text(json.dumps(out,indent=2)+'\n')
        del model, checkpoint, state
    assert torch.cuda.is_initialized()

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for key in ('repo','upstream','weights','output'):a.add_argument(key,type=Path)
    p=a.parse_args()
    main(p.repo,p.upstream,p.weights,p.output)
