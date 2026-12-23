"""Test exact read-only checkpoint assignment versus constructor and copy loading."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
REF=ROOT.parents[3]/'slices-inverse-generation'
ASSETS=REF/'local_runs/run-fetch-resumed/assets'
SOURCE=ASSETS/'SLICES-v4.0.2/MatterGPT/1_train_generate/model.py'
VOCAB=EXPS/'innovation2-wave8/config/c2-snapshot.json'
WEIGHTS=ASSETS/'weights'
SYSTEMS=('triclinic','monoclinic','orthorhombic','tetragonal','trigonal','hexagonal','cubic')


def events(seed, mode):
    start=perf_counter()
    import torch
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    import_s=perf_counter()-start
    t=perf_counter()
    f=WEIGHTS/f'mattergpt-p115-mle-seed{seed}-step2000.pt'
    locked={name:d for d,name in (line.split() for line in (WEIGHTS/'SHA256SUMS').read_text().splitlines())}
    actual=sha256(f.read_bytes()).hexdigest()
    assert actual==locked[f.name]
    module_sha=sha256(SOURCE.read_bytes()).hexdigest()
    assert module_sha=='706e9651c0bf704d001d508593deec5cb0b85416605f2553738e3bf7745464cc'
    source=importlib.util.spec_from_file_location('checkpoint_audit_mattergpt',SOURCE)
    module=importlib.util.module_from_spec(source)
    source.loader.exec_module(module)
    vocab=json.loads(VOCAB.read_bytes())['stoi']
    checked_s=perf_counter()-t
    cfg=module.MatterGPTConfig(vocab_size=len(vocab),block_size=415,n_layer=8,n_head=8,
                             n_embd=512,sym_dim=7,num_props=1)
    t=perf_counter()
    if mode=='meta_assign':
        with torch.device('meta'):
            model=module.MatterGPT(cfg)
    elif mode=='direct_assign':
        def deferred_init(*_):
            return None

        # This short-lived process owns construct/load. All skipped parameters
        # are verified by the strict load and state digest before comparison.
        with (patch.object(torch.nn.Linear, 'reset_parameters', deferred_init),
              patch.object(torch.nn.Embedding, 'reset_parameters', deferred_init),
              patch.object(module.MatterGPT, '_init_weights', deferred_init)):
            model=module.MatterGPT(cfg)
    else:
        model=module.MatterGPT(cfg)
    constructor_s=perf_counter()-t
    t=perf_counter()
    ckpt=torch.load(f,map_location='cpu',weights_only=True,mmap=mode!='copy')
    assert (ckpt['seed'],ckpt['arm'],ckpt['step'])==(seed,'MLE',2000)
    model.load_state_dict({k.removeprefix('base.'):v for k,v in ckpt['model'].items()},
                          strict=True,assign=mode!='copy')
    model.eval().requires_grad_(False)
    load_s=perf_counter()-t
    ready=perf_counter()-start
    roster=json.loads((EXPS/'innovation2-q01-oracle/config/roster-a.json').read_bytes())
    logits=sha256()
    first_forward_s=None
    with torch.inference_mode():
        for row in roster[:3]:
            words=row['raw'].split()
            cut=next(i for i,k in enumerate(words) if k.isdecimal())+1
            seq=torch.tensor([[vocab['>'],*[vocab[w] for w in words[:cut]]]],dtype=torch.long)
            sym=torch.nn.functional.one_hot(torch.tensor([SYSTEMS.index(row['phase'])]),7).float()
            pred=model(seq,prop=torch.tensor([[row['property']]]),sym=sym)[0]
            if first_forward_s is None:
                first_forward_s=perf_counter()-start
            logits.update(pred.contiguous().numpy().tobytes())
    checksum=sha256()
    for key,tensor in model.state_dict().items():
        assert tensor.device.type=='cpu'
        checksum.update(key.encode())
        checksum.update(tensor.detach().contiguous().numpy().tobytes())
    return dict(seed=seed,mode=mode,checkpoint_sha=actual,state_sha=checksum.hexdigest(),
                logits_sha=logits.hexdigest(),cpu_ready_s=ready,import_s=import_s,checked_s=checked_s,
                constructor_s=constructor_s,load_s=load_s,first_output_s=first_forward_s)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--single',choices=['copy','meta_assign','direct_assign'])
    parser.add_argument('--against',choices=['meta_assign','direct_assign'],default='meta_assign')
    parser.add_argument('--seed',type=int)
    args=parser.parse_args()
    if args.single:
        print(json.dumps(events(args.seed,args.single)))
        return
    samples=[]
    for seed in (9301,9302,9303):
        for repeat,modes in enumerate((('copy',args.against),(args.against,'copy'))):
            pair={}
            for mode in modes:
                result=subprocess.run([sys.executable,'-B',__file__,'--single',mode,'--seed',str(seed)],
                                      check=True,capture_output=True,text=True)
                pair[mode]=json.loads(result.stdout.splitlines()[-1])
            baseline,new=pair['copy'],pair[args.against]
            assert all(baseline[key]==new[key] for key in ('checkpoint_sha','state_sha','logits_sha'))
            samples.append(dict(seed=seed,repeat=repeat,same_cpu_state_and_logits=True,
                                cold_cpu_ready_s_saved=baseline['cpu_ready_s']-new['cpu_ready_s'],
                                first_output_s_saved=baseline['first_output_s']-new['first_output_s'],
                                **pair))
            print(seed,repeat,samples[-1]['cold_cpu_ready_s_saved'],flush=True)
    summary=dict(pairs=len(samples),median_cold_cpu_ready_s_saved=median(r['cold_cpu_ready_s_saved'] for r in samples),
                 median_first_output_s_saved=median(r['first_output_s_saved'] for r in samples))
    (ROOT/'raw'/f'checkpoint-{args.against}.json').write_text(json.dumps(dict(summary=summary,samples=samples),indent=2)+'\n')
    print(summary)


if __name__=='__main__':
    main()
