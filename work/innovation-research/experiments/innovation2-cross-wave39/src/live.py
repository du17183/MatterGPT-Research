"""Route unfinished sibling continuations between two frozen checkpoints."""
import ast
from concurrent.futures import ThreadPoolExecutor
from inspect import getsource, unwrap
import json
from pathlib import Path
import sys
from textwrap import dedent
from argparse import ArgumentParser
from time import perf_counter

import torch
from route import POINTS,SLOTS,activate,alternate

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path[:0]=[str(EXPS/folder/'src') for folder in (
    'innovation2-wave8','innovation2-routing-ablation','innovation2-wave5','innovation2-cross-wave19')]
from split_device import Validator
from grammar_snapshot import install
from pool_selection import publish
from prompt_parallel import prefill_parallel


def run_impl(base):
    source=unwrap(base.run)
    tree=ast.parse(dedent(getsource(source)))
    body=tree.body[0].body
    index=next(i for i,node in enumerate(body) if isinstance(node,ast.Assign) and ast.unparse(node.targets[0])=='tapes')
    body[index].value=ast.parse('np.random.default_rng(seed).random((6,416))[self.slots]',mode='eval').body
    loop,=[x for x in body if isinstance(x,ast.While)]
    loop.body[0:0]=ast.parse(
        "if self.can_switch and position-len(prompt) in _points and self.trigger(position):\n"
        "    return self.continue_other(target,seed,position,prop,sym,tapes,cold,t,launches,bucket)\n"
    ).body
    scope=dict(source.__globals__,_points=POINTS)
    exec(compile(ast.fix_missing_locations(tree),source.__code__.co_filename,'exec'),scope)
    return scope['run']


def build_adapter(base):
    impl=run_impl(base)

    class SplitLoop(base):
        def __init__(self,decoder,slots,get_other=None):
            super().__init__(decoder,len(slots))
            self.slots=list(slots)
            self.can_switch=get_other is not None
            self.get_other=get_other

        @torch.inference_mode()
        def run(self,target,seed,mode):
            info,rows=impl(self,target,seed,mode)
            for slot,row in zip(self.slots,rows,strict=True):
                row.update(draw=slot,request_id=f"{row['target_id']}-{slot}",reconstruction_seed=seed+slot)
            return info,rows

        def trigger(self,pos):
            partial=self.tokens[1:pos].T.tolist()
            alive=self.alive.tolist()
            words=[[self.d.g.itos[t] for t in r] for r,flag in zip(partial,alive,strict=True) if flag]
            if not words:
                return False
            cut=next(i for i,w in enumerate(words[0]) if w.isdecimal())
            return activate(words,cut)

        def continue_other(self,target,seed,pos,prop,sym,tapes,cold,start,launches,bucket):
            fallback=self.get_other()
            t0=perf_counter()
            for cap in bucket:
                fallback.compile(cap,8)
            torch.cuda.synchronize()
            cold+=perf_counter()-t0
            for name in ('phase','atom_count','fst','snd','cover','alive','failure','count','tokens','current'):
                getattr(fallback,name).copy_(getattr(self,name))
            # Completed lanes retain their original outputs. Only unfinished lanes
            # receive a new checkpoint identity and subsequent tokens.
            switched=fallback.alive.tolist()
            fallback.uniforms.copy_(self.uniforms)
            scores=prefill_parallel(fallback.kv,fallback.tokens[:pos].T.contiguous(),prop,sym)
            fallback.logits.copy_(scores[:,-1])
            fallback.d.hidden.clear()
            index=pos
            while index<416 and bool(fallback.alive.any()):
                cap=next((x for x in bucket if x>=index+9),416)
                fallback.graphs[(cap,8)].replay()
                index+=8
                launches+=1
            torch.cuda.synchronize()
            end=perf_counter()
            final=fallback.tokens.T.tolist()
            failure=fallback.failure.tolist()
            prompt_count=next(i for i,t in enumerate(final[0][1:]) if self.d.g.itos[t].isdecimal())+2
            rows=[]
            for lane,(r,failed,moved) in enumerate(zip(final,failure,switched,strict=True)):
                length=r.index(fallback.eos) if fallback.eos in r else len(r)
                status='DEAD_END' if failed else 'EOS' if length<416 else 'LENGTH_LIMIT'
                decoder=fallback.d if moved else self.d
                rows.append(decoder.row(r[:length],seed,lane,target,tapes[lane],status,
                                        length-prompt_count+int(status=='EOS')))
            info=dict(target=target['structure_group'],seed=seed,mode='bucket8',start=start,end=end,
                      wall_s=end-start,capture_s=cold,launches=launches,requests=self.size,native=0,
                      switch_position=pos,switched=[slot for slot,m in zip(self.slots,switched,strict=True) if m])
            return info,rows

    return SplitLoop


def main():
    apr=ArgumentParser()
    for k in ('repo','ref','roster','out'):
        apr.add_argument(k,type=Path)
    apr.add_argument('--base-seed',required=True,type=int)
    apr.add_argument('--seed',required=True,type=int)
    apr.add_argument('--targets',required=True,type=int)
    apr.add_argument('--batch',type=int,choices=[6])
    apr.add_argument('--mode',choices=['bucket8'])
    apr.add_argument('--publish-directly',action='store_true')
    args=apr.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    validator=Validator(args.repo,args.ref,args.out)
    try:
        install(args.repo,args.ref,SPLIT_SNAPSHOT,lambda _:False)
        from device_graph import DeviceLoop,Decoder,model_env

        torch.set_num_threads(1)
        torch.backends.cuda.matmul.fp32_precision='ieee'
        env=model_env(args.repo,args.ref,args.base_seed,incremental=True)
        (args.out/'model_ready.json.tmp').write_text(json.dumps(dict(ready=perf_counter()))+'\n')
        (args.out/'model_ready.json.tmp').replace(args.out/'model_ready.json')
        primary=Decoder(env)
        primary.base_seed=args.base_seed
        fallback=None
        alternate_hashes=None

        def standby():
            nonlocal fallback,alternate_hashes
            if fallback is None:
                seed=alternate(args.base_seed)
                new_env=model_env(args.repo,args.ref,seed,incremental=True)
                decoder=Decoder(new_env)
                decoder.base_seed=seed
                alternate_hashes=new_env[-1]
                fallback=DeviceLoop(decoder,3)
            return fallback

        with torch.inference_mode():
            adapter=build_adapter(DeviceLoop)
            even=adapter(primary,(0,2,4))
            odd=adapter(primary,SLOTS,standby)
        targets=json.loads(args.roster.read_bytes())[:args.targets]

        def finalize(index,info,rows):
            native=[row for row in rows if row['status']=='EOS']
            start=perf_counter()
            checked=validator.check([row['slices'] for row in native])
            for row,value in zip(native,checked,strict=True):
                row['native_parse']=value
            info.update(native_check_started=start,native_check_finished=perf_counter())
            selected=publish(rows,info,args.out,index,'s0n6g1')
            output=args.out/f'pool_{index:03d}.json'
            temporary=output.with_suffix('.tmp')
            temporary.write_text(json.dumps(dict(metrics=info,requests=selected),indent=2)+'\n')
            temporary.replace(output)
            return info

        with ThreadPoolExecutor(max_workers=1) as worker:
            pending=[]
            for i,target in enumerate(targets):
                started=perf_counter()
                left,a=even.run(target,args.seed+i,'bucket8')
                right,b=odd.run(target,args.seed+i,'bucket8')
                info=dict(right,start=started,end=perf_counter())
                info['wall_s']=info['end']-started
                info['launches']+=left['launches']
                info['capture_s']+=left['capture_s']
                rows=sorted([*a,*b],key=lambda r:r['draw'])
                pending.append(worker.submit(finalize,i,info,rows))
            completed=[x.result() for x in pending]
        (args.out/'results.json').write_text(json.dumps(dict(measurements=completed,weights=env[-1],
             alternate_weights=alternate_hashes,device=torch.cuda.get_device_name()),indent=2)+'\n')
    finally:
        validator.close()


SPLIT_SNAPSHOT=EXPS/'innovation2-wave8/config/c2-snapshot.json'

if __name__=='__main__':
    sys.argv.pop(1)
    main()
