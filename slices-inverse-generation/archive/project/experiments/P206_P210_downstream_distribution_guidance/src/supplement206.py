"""Generate the committed repeated trials on the original T_M adapter."""
import json
import torch
from time import perf_counter
from compose200 import Engine,scoring_records,write_rows,Composition
from conditional import fail_guard
from data189 import dump,sha
from paths206 import D

p=D/"supplement_plan.json"
lock=json.loads((D/"supplement_plan_receipt.json").read_text())
assert sha(p)==lock["sha"] and lock["requests"]==512
plan=json.loads(p.read_text())
device=torch.device("cuda")
fail_guard(device)
engine=Engine(device)
out=D/"p206_supplement"
out.mkdir()
start=perf_counter()
with (out/"raw.jsonl").open("x",buffering=1) as f, (out/"proposals.jsonl").open("x",buffering=1) as bank:
    for j,group in enumerate(plan,1):
        canonical=Composition.validate(group["atoms"],engine.idx).atoms
        assert list(canonical)==group["atoms"]
        tar=dict(id=group["group"],e=group["e"],b=group["b"],support={"category":group["support"]})
        cfg=dict(canonical_atoms=canonical,comp_status="VALID",comp_hash=group["composition_checkpoint_sha"],
            comp_forward_calls=0,comp_shared_seconds=0.,policy=group["proposal_source"],
            ordered_composition_logprob=group["ordered_composition_logprob"],historical_proposal=group["proposal_id"],
            historical_request=group["historical_request"],probability_is_for_current_target=group["probability_is_for_current_target"])
        entries=[dict(cfg,target_id=tar["id"],draw_index=i) for i in range(8)]
        rs=scoring_records(engine,tar,entries,"FrozenTM","p206 repeated","TM")
        for r in rs:
            r.update(comp_group=group["target_id"],dataset_group=group["group"],dataset_partition=group["split"])
        write_rows(bank,entries)
        write_rows(f,rs)
        if j%8==0:
            print(j,len(plan),perf_counter()-start,flush=True)
dump(out/"generation_receipt.json",dict(requests=512,groups=64,wall_s=perf_counter()-start,
       output_sha=sha(out/"raw.jsonl"),proposals_sha=sha(out/"proposals.jsonl")))
