"""Choose between declarations in one prefill, preserving the original C2 sampler."""
import ast
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import torch

from aligned_blend import physical_mix

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave7/src'))
from gated_live import SPLIT,build_device,remap
sys.path.insert(0,str(EXPS/'innovation2-cross-wave5/src'))
from loader_live import exact_loader
SLICER=EXPS/'innovation2-cross-wave6/src/slice_native.py'
from prefix_policy import site_block
from pool_selection import publish

sys.path.insert(0,str(EXPS/'innovation2-cross-wave12/src'))
from anchor import layouts
sys.path.insert(0,str(EXPS/'innovation2-cross-wave10/src'))
from prefill_coverage import features

RULE=json.loads((ROOT/'config/rule.json').read_bytes())


def factory(base):
    parent=build_device(base,'exact')
    class PrefillGate(parent):
        def initialize_with_likelihood(self,prompts,prop,sym,n,tapes,trial):
            self.phase.fill_(1)
            self.atom_count.fill_(n)
            self.fst.zero_()
            self.snd.zero_()
            self.cover.zero_()
            self.alive.fill_(True)
            self.failure.fill_(False)
            self.tokens.fill_(self.eos)
            matrix=torch.tensor(prompts,dtype=torch.long,device='cuda').T.contiguous()
            total=matrix.shape[0]
            self.tokens[:total].copy_(matrix)
            self.uniforms.copy_(tapes)
            self.kv.prefill(prop,sym)
            probe=[]
            for position in range(total):
                values=self.kv.step(position,matrix[position,:,None])
                if trial and total-n-2<=position<total-2:
                    probe.append(values[:,0])
            self.d.hidden.clear()
            self.logits.copy_(values[:,0])
            self.count.fill_(total)
            if not trial:
                return None
            indices=[0,*trial]
            atom_tokens=matrix[total-n-1:total-1,indices].unsqueeze(-1)
            scored=torch.stack(probe).index_select(1,torch.as_tensor(indices,device='cuda'))
            observed=scored.log_softmax(-1).gather(-1,atom_tokens).squeeze(-1).mean(0)
            return float(observed[1:].mean()-observed[0])

        def probabilities(self,n):
            legal=self.legal_mask()
            values=(self.logits/.9).masked_fill(~legal,-torch.inf)
            boundary=values.topk(50,dim=-1).values[:,-1:]
            trimmed=values.masked_fill(values<boundary,-torch.inf)
            mass,ids=trimmed.sort(dim=-1,descending=True)
            beyond=mass.softmax(-1).cumsum(-1)>.9
            beyond=torch.cat((torch.zeros_like(beyond[:,:1]),beyond[:,:-1]),dim=-1)
            return trimmed.masked_fill(beyond.scatter(1,ids,beyond),-torch.inf).softmax(-1)[:,self.index_ids[:n]].tolist()

        def blend_opening(self,proposed,identity):
            selectors=torch.tensor([0,*proposed],device='cuda')
            orders=torch.tensor([identity,*proposed.values()],device='cuda')
            ids=self.index_ids[:len(identity)]
            local=(self.logits[selectors[:,None],ids]/.9).softmax(-1)
            aligned=physical_mix(local,orders,RULE['blend_kind'],RULE['alpha'])
            self.logits[selectors[1:,None],ids]=0.9*aligned[1:].log()
        def copy_original(self,lanes,position):
            if not lanes:
                return
            ix=torch.tensor(lanes,device='cuda',dtype=torch.long)
            self.logits.index_copy_(0,ix,self.logits[:1].clone().expand(len(lanes),-1))
            self.tokens[:position].index_copy_(1,ix,self.tokens[:position,:1].clone().expand(-1,len(lanes)))
            for layer in self.kv.cache:
                prefix=layer[..., :position+1, :]
                same=prefix[:,:,:1].clone().expand(-1,-1,len(lanes),-1,-1,-1)
                prefix.index_copy_(2,ix,same)
        @torch.inference_mode()
        def run(self,target,seed,mode):
            assert self.size==6 and mode=='bucket8'
            prompt,prop,sym=self.d.setup(target,6)
            start=len(prompt)
            _,species=site_block([self.d.g.itos[i] for i in prompt[1:-1]],self.d.g)
            n=len(species)
            identity=tuple(range(n))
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
            lanes=RULE['lanes']
            options=layouts(RULE['metric'],species,limit=len(lanes))
            proposed=dict(zip(lanes[:len(options)],options,strict=True))
            words=[prompt[:-n-1]+[self.d.g.stoi[species[k]] for k in proposed.get(i,identity)]+[prompt[-1]]
                   for i in range(6)]
            margin=self.initialize_with_likelihood(words,prop,sym,n,tape,proposed)
            prefix=self.observed(start,start)[0]
            probs=self.probabilities(n)
            dist=[probs[0],*(probs[i] for i in proposed)]
            scored=features(dist,[identity,*options],species)
            use=bool(proposed) and scored['typed_coverage']>RULE['coverage_gate'] and margin<RULE['cutoff']
            scheduled=proposed if use else {}
            orders=[scheduled.get(i,identity) for i in range(6)]
            copy=[] if use else list(proposed)
            self.copy_original(copy,start)
            if use:
                self.blend_opening(proposed,identity)
            _,launches=self.advance(start,416,buckets)
            torch.cuda.synchronize()
            end_forward=perf_counter()
            self.d.hidden.clear()
            rows=[]
            for i,(sequence,failed) in enumerate(zip(self.tokens.T.tolist(),self.failure.tolist(),strict=True)):
                present=sequence.index(self.eos) if self.eos in sequence else len(sequence)
                stop='DEAD_END' if failed else 'EOS' if present<416 else 'LENGTH_LIMIT'
                row=self.d.row(sequence[:present],seed,i,target,drawn[i],stop,present-start+int(stop=='EOS'))
                rows.append(remap(row,self.d,orders[i]))
            end=perf_counter()
            return dict(target=target['structure_group'],seed=seed,mode=mode,wall_s=end-tick,
                        start=tick,end=end,capture_s=cold,native_and_result_readback_s=end-end_forward,
                        launches=launches,chunk=8,short_blocks=0,requests=6,
                        native=sum(row['native_parse'] for row in rows),
                        probe_launches=0,probe_depth=0,discarded_probe_rows=0,finished_probe_lanes=[],
                        prefill_calls=1,kv_copied_lanes=copy,prefill_alternatives=list(proposed),
                        first_action_scores=scored,prompt_logp_gain=margin,
                        recentered_first_action=bool(use),
                        site_permutation_lanes=list(scheduled),
                        alternative_site_orders=proposed,
                        probe_prefixes=[' '.join(prefix)]*6),rows
    return PrefillGate


def main():
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    method,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    body,=[n for n in method.body if isinstance(n,ast.Try)]
    bind,=[i for i,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
    body.body[bind+1:bind+1]=ast.parse('DeviceLoop = _adapter(DeviceLoop)\nmodel_env = _load(model_env)').body
    worker,=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Validator']
    init,=[n for n in worker.body if isinstance(n,ast.FunctionDef) and n.name=='__init__']
    native,=[n for n in init.body if isinstance(n,ast.Assign)
             and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='native']
    native.value=ast.Name('_sliced_native',ast.Load())
    finish,=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=='finalize']
    location,=[i for i,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='dest']
    finish.body[location:location]=ast.parse(
        "rows = _publish(rows, stats, args.out, j, 's0n6g1')").body
    sys.path.insert(0,str(SPLIT.parent))
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),
         dict(__file__=str(SPLIT),__name__='__main__',_publish=publish,_adapter=factory,_load=exact_loader,_sliced_native=SLICER))


if __name__=='__main__':
    main()
