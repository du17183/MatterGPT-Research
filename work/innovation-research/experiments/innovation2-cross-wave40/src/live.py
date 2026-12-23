"""W40 treatment adapter around the unchanged six-lane Torch decode and routing."""
import ast
from inspect import getsource, unwrap
from pathlib import Path
import sys
from textwrap import dedent
from time import perf_counter

import torch

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
SPLIT=EXPS/'innovation2-wave8/src/split_device.py'
sys.path[:0]=[str(EXPS/'innovation2-cross-wave37/src'),str(EXPS/'innovation2-routing-ablation/src'),
             str(EXPS/'innovation2-cross-wave19/src')]
from crossover import POINTS
from pool_selection import publish,structure
from prompt_parallel import prefill_parallel
from variants import certify_splice,enumerate_splices


def instrument(method):
    method=unwrap(method)
    tree=ast.parse(dedent(getsource(method)))
    body=tree.body[0].body
    loop,=[x for x in body if isinstance(x,ast.While)]
    loop.body[0:0]=ast.parse("if position-len(prompt) in _points:\n    self.intervene(position,x.n,prop,sym)").body
    scope=dict(method.__globals__,_points=POINTS)
    exec(compile(ast.fix_missing_locations(tree),method.__code__.co_filename,'exec'),scope)
    return scope['run']


def adapter(base,arm):
    live=instrument(base.run)

    class W40Loop(base):
        def run(self,target,seed,mode):
            self.splices=[]
            self.shadow_decisions=[]
            self.checkpoints=[]
            self.used=set()
            self.events=[]
            stats,rows=live(self,target,seed,mode)
            for entry,ev in zip(self.splices,self.events,strict=True):
                begin,mid,end=ev
                entry['kv_prefill_cuda_s']=begin.elapsed_time(mid)/1000
                entry['kv_copy_cuda_s']=mid.elapsed_time(end)/1000
            prompt_len=next(i for i,w in enumerate(rows[0]['slices'].split()) if w.isdecimal())+2
            stats.update(treatment=arm,prefix_splices=self.splices,shadow_decisions=self.shadow_decisions,
                         compatibility_calls=self.checkpoints,
                         transformer_logical_batched_calls=1+prompt_len+int(stats['launches'])*8,
                         extra_prefix_forward_calls=len(self.splices),
                         extra_prefix_token_count=sum(s['position'] for s in self.splices))
            return stats,rows

        def intervene(self,pos,n,prop,sym):
            opened=perf_counter()
            active=[i for i,flag in enumerate(self.alive.tolist()) if flag]
            row=dict(position=pos,active=len(active))
            self.checkpoints.append(row)
            if len(active)<3:
                row.update(passed=False,collection_s=perf_counter()-opened,rank_and_screen_s=0.,c2_check_s=0.)
                return
            tokens=self.tokens[1:pos].T.tolist()
            words={i:[self.d.g.itos[t] for t in tokens[i]] for i in active}
            cut=next(j for j,w in enumerate(words[active[0]]) if w.isdecimal())
            prepared=perf_counter()
            moves,counts=enumerate_splices(words,cut,self.used,structure,arm!='a1')
            finished_screen=perf_counter()
            row.update(counts,collection_s=prepared-opened,rank_and_screen_s=finished_screen-prepared)
            for plan in moves:
                state=certify_splice(plan.tokens,cut,plan.start,self.d.mask,self.d.Prefix)
                row['c2_attempts']=row.get('c2_attempts',0)+1
                if state is None:
                    row['c2_reject']=row.get('c2_reject',0)+1
                    continue
                row.update(passed=True,c2_check_s=perf_counter()-finished_screen)
                assert state.phase=='edge' and state.n==n
                dst=plan.lane
                self.used.add(dst)
                edit=dict(lane=dst,donor=plan.donor,offset=plan.start,donor_offset=plan.donor_start,
                          position=pos,coverage=state.coverage_bits,score=plan.score,
                          prefix_before=' '.join(words[dst]),prefix_after=' '.join(plan.tokens),
                          donor_prefix=' '.join(words[plan.donor]),
                          first_changed_slices_index=next(i for i,(x,y) in enumerate(zip(words[dst],plan.tokens,strict=True)) if x!=y))
                if arm=='shadow':
                    self.shadow_decisions.append(edit)
                    return
                opt_start=perf_counter()
                if not hasattr(self,'scratch'):
                    self.scratch=type(self.kv)(self.model,1,'packed')
                full=[self.d.v['>'],*[self.d.v[w] for w in plan.tokens]]
                ids=torch.tensor(full,device='cuda')
                begin,mid,end=(torch.cuda.Event(enable_timing=True) for _ in range(3))
                begin.record()
                scores=prefill_parallel(self.scratch,ids[None],prop[dst:dst+1],sym[dst:dst+1])
                mid.record()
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
                end.record()
                edit['edit_wall_s']=perf_counter()-opt_start
                self.events.append((begin,mid,end))
                self.splices.append(edit)
                return
            row.update(passed=False,c2_check_s=perf_counter()-finished_screen)

    return W40Loop


def main(arm):
    assert arm in ('a1','a3','shadow')
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    method,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    body,=[n for n in method.body if isinstance(n,ast.Try)]
    i,=[j for j,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
    body.body[i+1:i+1]=ast.parse('DeviceLoop = _adapter(DeviceLoop,_arm)').body
    finish,=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=='finalize']
    i,=[j for j,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='dest']
    finish.body[i:i]=ast.parse("rows = _publish(rows,stats,args.out,j,'s0n6g1')").body
    sys.path.insert(0,str(SPLIT.parent))
    scope=dict(__file__=str(SPLIT),__name__='__main__',_publish=publish,_adapter=adapter,_arm=arm)
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),scope)


if __name__=='__main__':
    main(sys.argv.pop(1))
