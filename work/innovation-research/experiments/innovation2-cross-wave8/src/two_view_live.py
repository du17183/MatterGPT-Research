"""Compare two partial declaration views, then continue exactly six selected lane states."""
import ast
from inspect import getsource
from pathlib import Path
import sys
from textwrap import dedent
from time import perf_counter
from types import MethodType

import numpy as np
import torch

from views import EXPS, PROBE, candidates, transformed, signatures
from prefix_policy import choose_permutations, site_block
from gated_live import SPLIT, build_device, remap
from pool_selection import publish

ROW_FIELDS=('phase','fst','snd','alive','failure','cover','current','logits')


def guarded_step(base):
    scope=dict(base.step.__globals__)
    src=dedent(getsource(base.step))
    tree=ast.parse(src)
    method=tree.body[0]
    point,=[i for i,n in enumerate(method.body)
            if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='valid']
    method.body[point:point]=ast.parse(
        'cancelled = allowed_now & (t == self.eos)\n'
        'self.cancelled_preview.logical_or_(cancelled)').body
    destination,=[i for i,n in enumerate(method.body)
                  if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='emitted']
    method.body[destination+1:destination+1]=ast.parse(
        'emitted = torch.where(cancelled, previous, emitted)').body
    exec(compile(ast.fix_missing_locations(tree),base.step.__code__.co_filename,'exec'),scope)
    return scope['step']


def adapter(base):
    parent=build_device(base,'exact')
    trial_step=guarded_step(base)

    class MatchedViewDevice(parent):
        def __init__(self,decoder,batch):
            super().__init__(decoder,batch)
            self.preview_graphs={}
            self.cancelled_preview=torch.zeros_like(self.alive)

        def ready_preview_graph(self,cap):
            if (cap,8) in self.preview_graphs:
                return
            normal=self.graphs
            self.graphs=self.preview_graphs
            self.step=MethodType(trial_step,self)
            try:
                self.compile(cap,8)
            finally:
                self.graphs=normal
                del self.step

        def save_prefix(self,position):
            fields={name:getattr(self,name).clone() for name in ROW_FIELDS}
            tokens=self.tokens[:position].clone()
            cache=[layer[..., :position+1, :].clone() for layer in self.kv.cache]
            return fields,tokens,cache

        def restore(self,checkpoint,position,keep):
            if not keep:
                return
            ix=torch.tensor(keep,device='cuda',dtype=torch.long)
            values,tokens,layers=checkpoint
            for name,data in values.items():
                getattr(self,name).index_copy_(0,ix,data.index_select(0,ix))
            self.tokens[:position].index_copy_(1,ix,tokens.index_select(1,ix))
            for target,saved in zip(self.kv.cache,layers,strict=True):
                target[..., :position+1, :].index_copy_(2,ix,saved.index_select(2,ix))

        @torch.inference_mode()
        def run(self,target,seed,mode):
            assert self.size==6 and mode=='bucket8'
            prompt,prop,sym=self.d.setup(target,self.size)
            start=len(prompt)
            buckets=(112,222,416)
            clock=perf_counter()
            for cap in buckets:
                self.compile(cap,8)
            torch.cuda.synchronize()
            cold=perf_counter()-clock
            tick=perf_counter()
            drawn=np.random.default_rng(seed).random((6,416))
            tape=torch.tensor(drawn,device='cuda')
            header,species=site_block([self.d.g.itos[i] for i in prompt[1:-1]],self.d.g)
            n=len(species)
            identity=tuple(range(n))
            options=choose_permutations(species)
            possible={i+3:order for i,order in enumerate(options)}
            self.initialize([prompt]*6,prop,sym,n,tape)
            position,old_rounds=self.advance(start,start+PROBE,buckets)
            original=self.observed(position,start)
            active=self.alive.tolist()
            locked=[i for i,v in enumerate(active) if not v]
            old_signature=[signatures(seq,species) for seq in original]
            old_keys=[record['periodic'] for record in old_signature]
            guard_names=('periodic',)
            # With six original periodic classes and a no-loss guard, changing a
            # lane cannot increase coverage while retaining all six classes.
            trial_lanes=[i for i in possible if active[i]] if len(set(old_keys))<6 else []
            selected=()
            new_rounds=0
            cancelled=[]
            early_gain=0
            if trial_lanes and position==start+PROBE:
                saved=self.save_prefix(position)
                cap=next(k for k in buckets if k>=position+1)
                self.ready_preview_graph(cap)
                proposals=[possible[i] if i in trial_lanes else identity for i in range(6)]
                prompts=[prompt[:-n-1]+[self.d.g.stoi[species[k]] for k in order]+[prompt[-1]]
                         for order in proposals]
                self.initialize(prompts,prop,sym,n,tape)
                self.alive.copy_(torch.tensor([i in trial_lanes for i in range(6)],
                                              dtype=torch.bool,device='cuda'))
                self.cancelled_preview.zero_()
                preview=self.preview_graphs[(cap,8)]
                for _ in range(old_rounds):
                    preview.replay()
                    new_rounds+=1
                alternative=self.observed(position,start)
                alt_completed=self.cancelled_preview.tolist()
                alt_live=self.alive.tolist()
                cancelled=[i for i in trial_lanes if alt_completed[i] or not alt_live[i]]
                alt_signatures={}
                for i in trial_lanes:
                    if i not in cancelled:
                        partial=transformed(alternative[i],possible[i],self.d.g)
                        if partial is not None:
                            alt_signatures[i]=signatures(partial,species)
                selected,early_gain=candidates(old_signature,alt_signatures,guard_names,'quotient_wl')
                keep=[i for i in range(6) if i not in selected]
                self.restore(saved,position,keep)
            more=0
            if bool(self.alive.any().item()):
                position,more=self.advance(position,416,buckets)
            torch.cuda.synchronize()
            end_forward=perf_counter()
            self.d.hidden.clear()
            raw=self.tokens.T.tolist()
            fails=self.failure.tolist()
            rows=[]
            for i,sequence in enumerate(raw):
                present=sequence.index(self.eos) if self.eos in sequence else len(sequence)
                stop='DEAD_END' if fails[i] else 'EOS' if present<416 else 'LENGTH_LIMIT'
                row=self.d.row(sequence[:present],seed,i,target,drawn[i],stop,present-start+int(stop=='EOS'))
                rows.append(remap(row,self.d,possible[i] if i in selected else identity))
            end=perf_counter()
            return dict(target=target['structure_group'],seed=seed,mode=mode,wall_s=end-tick,
                        start=tick,end=end,capture_s=cold,native_and_result_readback_s=end-end_forward,
                        launches=old_rounds+new_rounds+more,chunk=8,short_blocks=0,requests=6,
                        native=sum(row['native_parse'] for row in rows),
                        probe_launches=old_rounds,probe_depth=PROBE,discarded_probe_rows=0,
                        alternate_probe_launches=new_rounds,alternate_attempted_lanes=trial_lanes,
                        cancelled_alternate_lanes=cancelled,finished_probe_lanes=locked,
                        early_wl_gain=early_gain,site_permutation_lanes=list(selected),
                        probe_prefixes=[' '.join(row) for row in original]),rows

    return MatchedViewDevice


def main():
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    method,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    body,=[n for n in method.body if isinstance(n,ast.Try)]
    bind,=[i for i,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
    body.body[bind+1:bind+1]=ast.parse('DeviceLoop = _adapter(DeviceLoop)').body
    finish,=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=='finalize']
    location,=[i for i,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='dest']
    finish.body[location:location]=ast.parse(
        "rows = _publish(rows, stats, args.out, j, 's0n6g1')").body
    sys.path.insert(0,str(SPLIT.parent))
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),
         dict(__file__=str(SPLIT),__name__='__main__',_publish=publish,_adapter=adapter))


if __name__=='__main__':
    main()
