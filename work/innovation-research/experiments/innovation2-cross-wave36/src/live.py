"""Inject block coupling without editing logits, attention, C2 or B3."""
import ast
from inspect import getsource, unwrap
import json
from pathlib import Path
import sys
from textwrap import dedent

import torch

from hashlib import sha256

from temporal import coordinated
from cohort_guard import protect

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave31/src'))
from block import describe,partition

SPLIT=EXPS/'innovation2-wave8/src/split_device.py'
sys.path.insert(0,str(EXPS/'innovation2-routing-ablation/src'))
from pool_selection import publish


def instrument(method):
    method=unwrap(method)
    tree=ast.parse(dedent(getsource(method)))
    body=tree.body[0].body
    loop,=[x for x in body if isinstance(x,ast.While)]
    hook=ast.parse("if position-len(prompt) in self.points:\n    self.intervene(position,position-len(prompt),x.n,tapes)")
    idx=body.index(loop)
    body[idx:idx]=ast.parse("self.initialize_tape(tapes)").body
    loop.body[0:0]=hook.body
    scope=dict(method.__globals__)
    exec(compile(ast.fix_missing_locations(tree),method.__code__.co_filename,'exec'),scope)
    return scope['run']


def adapter(base,policy):
    live=instrument(base.run)

    class BlockDecoder(base):
        def run(self,target,seed,mode):
            self.points=policy['points']
            self.seed=seed
            self.previous={}
            self.epochs=[]
            self.effective=None
            stats,rows=live(self,target,seed,mode)
            stats.update(block_policy=policy,block_epochs=self.epochs,
                         effective_tape_sha=[sha256(row.tobytes()).hexdigest() for row in self.effective])
            return stats,rows

        def initialize_tape(self,tapes):
            self.effective=tapes.copy()

        def intervene(self,position,offset,n,tapes):
            live_lanes=[i for i,alive in enumerate(self.alive.tolist()) if alive]
            if len(live_lanes)<2:
                return
            if policy['signal']=='all':
                groups=[live_lanes]
            else:
                prefixes=self.tokens[1:position].T.tolist()
                translated=policy['signal'].startswith('translated')
                observed={i:describe([self.d.g.itos[j] for j in prefixes[i]],n,translated)
                          for i in live_lanes}
                groups=partition(observed,self.previous,policy['signal'])
                self.previous=observed
            start=position-1
            end=min(start+int(policy['design'][-2:]),tapes.shape[1])
            allocations=protect(groups,observed,policy['guard'])
            for group,receivers in allocations:
                replacement=coordinated(tapes,group,start,self.seed,policy['pattern'],policy['coordination'])
                for lane in receivers:
                    self.effective[lane,start:end]=replacement[group.index(lane)]
            if allocations:
                self.uniforms[:,start:end].copy_(torch.as_tensor(self.effective[:,start:end],device='cuda'))
                self.epochs.append(dict(offset=offset,position=position,groups=groups,
                                        changed_lanes=[lane for _,receivers in allocations for lane in receivers],
                                        end=end,n_live=len(live_lanes)))

    return BlockDecoder


def main(arm):
    policy=json.loads((ROOT/'config/rules.json').read_bytes())[arm]
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    method,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    body,=[n for n in method.body if isinstance(n,ast.Try)]
    i,=[j for j,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
    body.body[i+1:i+1]=ast.parse('DeviceLoop = _adapter(DeviceLoop,_policy)').body
    finish,=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=='finalize']
    i,=[j for j,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='dest']
    finish.body[i:i]=ast.parse("rows = _publish(rows,stats,args.out,j,'s0n6g1')").body
    sys.path.insert(0,str(SPLIT.parent))
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),
         dict(__file__=str(SPLIT),__name__='__main__',_publish=publish,_policy=policy,_adapter=adapter))


if __name__=='__main__':
    main(sys.argv.pop(1))
