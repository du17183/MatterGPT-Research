"""A verified edge fragment crossover during normal six-lane GPU decoding."""
import ast
from inspect import getsource, unwrap
from pathlib import Path
import sys
from textwrap import dedent

import torch

from crossover import POINTS,certificate,shortlist

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
SPLIT=EXPS/'innovation2-wave8/src/split_device.py'
sys.path[:0]=[str(EXPS/'innovation2-routing-ablation/src'),
             str(EXPS/'innovation2-cross-wave19/src')]
from pool_selection import publish,structure
from prompt_parallel import prefill_parallel


def instrument(method):
    method=unwrap(method)
    tree=ast.parse(dedent(getsource(method)))
    body=tree.body[0].body
    loop,=[x for x in body if isinstance(x,ast.While)]
    hook=ast.parse("if position-len(prompt) in _points:\n    self.intervene(position,x.n,prop,sym)")
    loop.body[0:0]=hook.body
    scope=dict(method.__globals__,_points=POINTS)
    exec(compile(ast.fix_missing_locations(tree),method.__code__.co_filename,'exec'),scope)
    return scope['run']


def adapter(base):
    live=instrument(base.run)

    class CrossoverDecoder(base):
        def run(self,target,seed,mode):
            self.edits=[]
            self.used=set()
            stats,rows=live(self,target,seed,mode)
            stats['prefix_splices']=self.edits
            return stats,rows

        def intervene(self,pos,n,prop,sym):
            active=[i for i,flag in enumerate(self.alive.tolist()) if flag]
            if len(active)<3:
                return
            tokens=self.tokens[1:pos].T.tolist()
            words={i:[self.d.g.itos[t] for t in tokens[i]] for i in active}
            cut=next(j for j,w in enumerate(words[active[0]]) if w.isdecimal())
            candidates=shortlist(words,cut,self.used,structure)
            for plan in candidates:
                state=certificate(plan.tokens,cut,plan.start,self.d.mask,self.d.Prefix)
                if state is None:
                    continue
                assert state.phase=='edge' and state.n==n
                if not hasattr(self,'scratch'):
                    self.scratch=type(self.kv)(self.model,1,'packed')
                dst=plan.lane
                full=[self.d.v['>'],*[self.d.v[w] for w in plan.tokens]]
                ids=torch.tensor(full,device='cuda')
                scores=prefill_parallel(self.scratch,ids[None],prop[dst:dst+1],sym[dst:dst+1])
                self.d.hidden.clear()
                for cache,patch in zip(self.kv.cache,self.scratch.cache,strict=True):
                    cache[:,:,dst:dst+1,:,:pos+1,:].copy_(patch[:,:,:,:,:pos+1,:])
                self.tokens[:pos,dst].copy_(ids)
                self.logits[dst].copy_(scores[0,-1])
                self.cover[dst].copy_(torch.tensor(
                    [bool((state.coverage_bits>>i)&1) for i in range(self.cover.shape[1])],
                    device='cuda'))
                self.fst[dst].fill_(state.u)
                self.snd[dst].fill_(state.v)
                self.current[dst].copy_(ids[-1])
                self.used.add(dst)
                self.edits.append(dict(lane=dst,donor=plan.donor,offset=plan.start,
                    donor_offset=plan.donor_start,position=pos,coverage=state.coverage_bits,
                    prefix_before=' '.join(words[dst]),prefix_after=' '.join(plan.tokens),
                    donor_prefix=' '.join(words[plan.donor]),score=plan.score))
                break

    return CrossoverDecoder


def main():
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    method,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    body,=[n for n in method.body if isinstance(n,ast.Try)]
    i,=[j for j,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
    body.body[i+1:i+1]=ast.parse('DeviceLoop = _adapter(DeviceLoop)').body
    finish,=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=='finalize']
    i,=[j for j,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='dest']
    finish.body[i:i]=ast.parse("rows = _publish(rows,stats,args.out,j,'s0n6g1')").body
    sys.path.insert(0,str(SPLIT.parent))
    scope=dict(__file__=str(SPLIT),__name__='__main__',_publish=publish,_adapter=adapter)
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),scope)


if __name__=='__main__':
    sys.argv.pop(1)
    main()
