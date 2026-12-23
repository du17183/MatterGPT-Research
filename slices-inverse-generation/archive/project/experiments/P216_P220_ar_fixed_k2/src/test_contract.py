"""CPU correctness under frozen weights, separate from the held-out Pilot."""
import csv
import os
import numpy as np
import torch
import ar
from assets import CP, ROOT, assert_inputs, write
from branch import BOUNDARIES, Decoder, Request, clone_state, state_record, WINDOW, tape
from mask30 import Masks
from selection import choose, funded_prefix

OUT = ROOT/"P217_autoregressive_branch_implementation"

def csvlog(name, results):
    with (OUT/name).open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=("test","status","value"))
        w.writeheader()
        w.writerows(dict(test=k,status="PASS",value=v) for k,v in results)

def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES")=="" and not torch.cuda.is_initialized()
    torch.set_num_threads(1)
    checked=assert_inputs()
    model=ar.load(CP,"cpu")
    dec=Decoder(model)
    key,cond="frozen-cpu-only-0",(-.1,.5)
    a, photos, d0=dec.run([Request(key,cond,capture=BOUNDARIES)])
    a=a[0]; photos=photos[0]
    print("CPU reference",a["terminal"],len(a["tokens"]),list(photos),flush=True)
    assert a["c2_pass"] and "first_edge" in photos
    s=photos["first_edge"]
    xy=(cond[0]+.15,cond[1]-.15)
    f,_,cost=dec.run([Request(key,cond,snapshot=s)])
    bare,_,_=dec.run([Request(key,cond)])
    shifted,_,shift_cost=dec.run([Request(key,xy,snapshot=s)])
    from_prefix,_,_=dec.run([Request(key,xy,prefix=s.tokens)])
    rng=tape(key,"cpu")[1]
    assert f[0]["tokens"]==a["tokens"]==bare[0]["tokens"]
    assert f[0]["token_trace"]==a["token_trace"]==bare[0]["token_trace"]
    assert shifted[0]["tokens"]==from_prefix[0]["tokens"]
    assert shifted[0]["token_trace"][len(s.tokens):]==from_prefix[0]["token_trace"]
    assert set(cost["calls"])=={"suffix_physical_forwards"} or not cost["calls"]
    assert shift_cost["calls"]["token_prefill_physical_forwards"]==len(s.tokens)+1
    assert tuple(x[2] for x in a["token_trace"])==tuple(rng[:len(a["token_trace"])].tolist())
    snap=state_record(s.state,Masks(ar.C2),WINDOW-len(s.tokens))
    left,right=clone_state(s.state),clone_state(s.state)
    masks=Masks(ar.C2)
    token=next(t for t in snap["legal_ids"] if t!=ar.EOS)
    left.append(ar.TOKENS[token])
    assert left.words!=right.words and left.words is not right.words and left.keys is not right.keys
    left.covered.clear(); left.keys.clear()
    assert state_record(right,masks,WINDOW-len(s.tokens))==snap
    assert state_record(s.state,masks,WINDOW-len(s.tokens))==snap
    assert left.g is s.state.g and right.g is s.state.g
    assert set(photos)<=set(BOUNDARIES) and all(v.state.phase=="edge" for v in photos.values())

    with torch.inference_mode():
        x=torch.tensor([[ar.BOS,*s.tokens]])
        sym=torch.zeros(1,7)
        dense=model(x,prop=torch.tensor([cond]),sym=sym)[0][0,-1]
        changed=model(x,prop=torch.tensor([xy]),sym=sym)[0][0,-1]
        diff=float((dense-s.logits).abs().max())
        wrong=float((changed-s.logits).abs().max())
        dz=model(torch.tensor([[ar.BOS,*a["tokens"]]]),prop=torch.tensor([cond]),sym=sym)[0][0]
        # Native dense forward over the whole realized sequence remains causal.
        state=ar.Prefix(ar.C2); mask=Masks(ar.C2)
        q=[]
        for j,(tok,prob,u) in enumerate(a["token_trace"]):
            z=torch.full_like(dz[j],-torch.inf)
            ids=mask.allowed_ids(state,WINDOW-j)
            z[list(ids)]=dz[j,list(ids)]
            p=z.softmax(-1)
            picked=int((p.cumsum(-1)<u).sum().clamp_max(len(p)-1))
            assert tok==picked
            q.append(abs(float(p[tok])-prob))
            state.append(ar.TOKENS[tok])
        dp=max(q)
        assert diff<=2e-5 and dp<=2e-5 and wrong>1e-5
    batch,_,db=dec.run([Request(key,cond),Request(key+"B",xy)])
    assert batch[0]["tokens"]==a["tokens"] and batch[0]["terminal"]==a["terminal"]
    assert max(abs(q[1]-p[1]) for q,p in zip(batch[0]["token_trace"],a["token_trace"],strict=True))<=2e-5
    good=dict(id="C0",valid=True,relax=True,c2_pass=True,native_pass=True,eform_error=.34,gap_error=.47)
    better=good|dict(id="branch",eform_error=.20,gap_error=.35)
    bad=better|dict(valid=False,id="invalid")
    bad_ref=good|dict(valid=False)
    assert choose(good,[bad])[0] is good and choose(good,[better])[0] is better
    assert choose(bad_ref,[bad])[0] is bad_ref and not choose(bad_ref,[bad])[1]["successful_fallback"]
    assert choose(good,[better|dict(relax=False)])[0] is good
    assert choose(good,[better|dict(gap_error=.60)])[0] is good
    timing=dict(generation_share_s=1,endpoint_check_s=1,reconstruction_s=1,p0_s=1,alignn_s=1,metric_s=1)
    first,second=good|timing,better|timing
    assert funded_prefix(first,[second],11)==([first],6)
    assert funded_prefix(first,[second],12)==([first,second],12)
    csvlog("P217_KV_Cache_Tests.csv",[
        ("conditional_dense_incremental_logits",diff),("masked_dense_probability",dp),
        ("dense_native_C0_full_token_parity",len(a["token_trace"])),("same_condition_exact_resume",True),
        ("changed_condition_replay_exact",True),("stale_condition_detectable",wrong),("mixed_batch_endpoint_parity",True),
        ("frozen_source_integrity",len(checked))])
    csvlog("P217_C2_Independent_State_Tests.csv",[
        ("complete_event_only",len(photos)),("node_endpoint_coverage_mask_clone",True),
        ("branch_state_and_reference_isolated",True),("private_rng_tape",len(a["token_trace"]))])
    csvlog("P217_Reference_Fallback_Tests.csv",[
        ("C0_exact_object",True),("invalid_C0_not_success",True),("quality_or_attribute_guard",True),
        ("valid_improvement_selected",True),("under_budget_admission_math",True)])
    write(OUT/"P217_Compute_Accounting.json",dict(reference=d0,cache_resume=cost,recondition=shift_cost,batch=db))
    graphs={"c0":a,"same_condition":f[0],"shifted":shifted[0],"reference_snapshots":{k:v.record for k,v in photos.items()}}
    write(OUT/"engineering_traces_not_pilot.json",graphs)
    assert not torch.cuda.is_initialized()
    write(OUT/"cpu_gate.json",dict(status="PASS",cuda_initialized=False,c0_length=len(a["tokens"]),
         cpu_only_development_trace=True,frozen_files=checked))
    print("PASS CPU identity, native logits, full sampled sequence, branch isolation, fallback and budgets",flush=True)

if __name__=="__main__":
    main()
