"""Generate two declaration alternates alongside four original candidates."""
import ast
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave7/src'))
from gated_live import SPLIT,build_device,remap
from prefix_policy import choose_permutations,site_block

from reserve import choose,observations,select

RULE=json.loads((ROOT/'config/rule.json').read_bytes())


def publish_reserved(rows,stats,out,pool,_):
    proposals,stock,counts=choose(rows,3,True,True)
    state=observations(rows)
    selected=select(state,RULE['view'],RULE['margin'])
    assert len(selected)==3 and len(set(selected))==3
    assert sum('site_order' in rows[i] for i in selected)<=1
    if 4 in state[0]:
        assert 4 in selected
    queue=[]
    for i,row in enumerate(proposals):
        row['kept_slot']=selected.index(i) if i in selected else None
    for slot,i in enumerate(selected):
        row=proposals[i]
        queue.append(dict(row,proposal_request_id=row['request_id'],draw=slot,
                          request_id=f"{row['target_id']}-{slot}"))
    ledger=out/'proposal-ledger'
    ledger.mkdir(exist_ok=True)
    (ledger/f'{pool:03d}.json').write_text(json.dumps(dict(proposals=proposals,selected=selected,
        default_selected=stock,anchor_selected=state[0],counts=counts,mode='protected-orbit'),indent=2)+'\n')
    stats.update(gpu_proposals=6,proposal_counts=counts,requests=3,native=sum(q['native_parse'] for q in queue),
                 default_slots=stock,anchor_slots=state[0],reserved_slots=selected)
    return queue


def factory(base):
    parent=build_device(base,'exact')
    class ProtectedOrbit(parent):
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
            options=choose_permutations(species)
            scheduled={i+3:order for i,order in enumerate(options) if i!=1}
            orders=[scheduled.get(i,identity) for i in range(6)]
            words=[prompt[:-n-1]+[self.d.g.stoi[species[k]] for k in order]+[prompt[-1]]
                   for order in orders]
            self.initialize(words,prop,sym,n,tape)
            prefix=self.observed(start,start)[0]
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
                        prefill_calls=1,site_permutation_lanes=list(scheduled),
                        probe_prefixes=[' '.join(prefix)]*6),rows
    return ProtectedOrbit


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
         dict(__file__=str(SPLIT),__name__='__main__',_publish=publish_reserved,_adapter=factory))


if __name__=='__main__':
    main()
