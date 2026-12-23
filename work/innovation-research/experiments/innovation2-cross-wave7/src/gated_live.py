"""Keep the existing CUDA sampler and B3 budget while gating declaration views."""
import ast
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import torch

from prefix_policy import EXPS, PROBE, NETWORK_ARMS, decide
from orbit_live import remap
from pool_selection import publish

SPLIT=EXPS/'innovation2-wave8/src/split_device.py'


def build_device(base, arm):
    class GatedDevice(base):
        """Uses the frozen graph capture, legal mask, sampler and packed Transformer."""

        def initialize(self,prompts,prop,sym,n,tapes):
            self.phase.fill_(1)
            self.atom_count.fill_(n)
            self.fst.zero_()
            self.snd.zero_()
            self.cover.zero_()
            self.alive.fill_(True)
            self.failure.fill_(False)
            self.tokens.fill_(self.eos)
            matrix=torch.tensor(prompts,dtype=torch.long,device='cuda').T.contiguous()
            self.tokens[:matrix.shape[0]].copy_(matrix)
            self.uniforms.copy_(tapes)
            self.kv.prefill(prop,sym)
            for position in range(matrix.shape[0]):
                values=self.kv.step(position,matrix[position,:,None])
            self.d.hidden.clear()
            self.logits.copy_(values[:,0])
            self.count.fill_(matrix.shape[0])

        def advance(self,position,limit,buckets):
            launches=0
            for _ in range(0,max(0,limit-position),8):
                cap=next((j for j in buckets if j>=position+9),416)
                self.graphs[(cap,8)].replay()
                position+=8
                launches+=1
                if not int(self.alive.any()):
                    break
            return position,launches

        def observed(self,position,start):
            prefix=[]
            for seq in self.tokens.T[:,:position].tolist():
                end=seq.index(self.eos) if self.eos in seq else len(seq)
                assert end>=start
                prefix.append([self.d.g.itos[i] for i in seq[1:end]])
            return prefix

        @torch.inference_mode()
        def run(self,target,seed,mode):
            assert self.size==6 and mode=='bucket8'
            prompt,prop,sym=self.d.setup(target,self.size)
            start=len(prompt)
            buckets=(112,222,416)
            torch.cuda.synchronize()
            clock=perf_counter()
            for cap in buckets:
                self.compile(cap,8)
            torch.cuda.synchronize()
            cold=perf_counter()-clock
            tick=perf_counter()
            drawn=np.random.default_rng(seed).random((6,416))
            tape=torch.tensor(drawn,device='cuda')
            probe=[]
            probe_launches=0
            position=start
            frozen={}
            locked=[]
            if arm!='unconditional':
                self.initialize([prompt]*6,prop,sym,sum(w in self.d.g.elements for w in
                                                        (self.d.g.itos[i] for i in prompt[1:-1])),tape)
                position,probe_launches=self.advance(start,start+PROBE,buckets)
                probe=self.observed(position,start)
                locked=[i for i,alive in enumerate(self.alive.tolist()) if not alive]
            species,scheduled=decide(arm,probe,self.d.g,prompt)
            for i in locked:
                scheduled.pop(i,None)
            identity=tuple(range(len(species)))
            orders=[scheduled.get(i,identity) for i in range(6)]
            if scheduled or arm=='unconditional':
                if locked:
                    previous_raw=self.tokens.T[:,:position].tolist()
                    previous_failure=self.failure.tolist()
                    frozen={i:(previous_raw[i],previous_failure[i]) for i in locked}
                n=len(species)
                prompts=[prompt[:-n-1]+[self.d.g.stoi[species[k]] for k in order]+[prompt[-1]]
                         for order in orders]
                assert all(len(row)==start for row in prompts)
                self.initialize(prompts,prop,sym,len(species),tape)
                for i in locked:
                    self.alive[i]=False
                position=start
            launches=0
            if position==start or bool(self.alive.any().item()):
                position,launches=self.advance(position,416,buckets)
            torch.cuda.synchronize()
            end_forward=perf_counter()
            self.d.hidden.clear()
            raw=self.tokens.T.tolist()
            fails=self.failure.tolist()
            rows=[]
            for i,sequence in enumerate(raw):
                sequence,failure=frozen.get(i,(sequence,fails[i]))
                present=sequence.index(self.eos) if self.eos in sequence else len(sequence)
                stop='DEAD_END' if failure else 'EOS' if present<416 else 'LENGTH_LIMIT'
                row=self.d.row(sequence[:present],seed,i,target,drawn[i],stop,present-start+int(stop=='EOS'))
                rows.append(remap(row,self.d,orders[i]))
            end=perf_counter()
            return dict(target=target['structure_group'],seed=seed,mode=mode,wall_s=end-tick,
                        start=tick,end=end,capture_s=cold,native_and_result_readback_s=end-end_forward,
                        launches=launches+probe_launches,chunk=8,short_blocks=0,requests=6,
                        native=sum(row['native_parse'] for row in rows),
                        probe_launches=probe_launches,probe_depth=PROBE if probe else 0,
                        discarded_probe_rows=6-len(locked) if scheduled and probe else 0,
                        finished_probe_lanes=locked,
                        site_permutation_lanes=list(scheduled),probe_prefixes=[' '.join(p) for p in probe]),rows

    return GatedDevice


def main():
    arm=sys.argv.pop(1)
    assert arm in NETWORK_ARMS
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    method,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    enclosed,=[n for n in method.body if isinstance(n,ast.Try)]
    after,=[i for i,n in enumerate(enclosed.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
    enclosed.body[after+1:after+1]=ast.parse('DeviceLoop = _build(DeviceLoop, _arm)').body
    finish,=[n for n in enclosed.body if isinstance(n,ast.FunctionDef) and n.name=='finalize']
    location,=[i for i,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='dest']
    finish.body[location:location]=ast.parse(
        "rows = _publish(rows, stats, args.out, j, 's0n6g1')").body
    sys.path.insert(0,str(SPLIT.parent))
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),
         dict(__file__=str(SPLIT),__name__='__main__',_publish=publish,_build=build_device,_arm=arm))


if __name__=='__main__':
    main()
