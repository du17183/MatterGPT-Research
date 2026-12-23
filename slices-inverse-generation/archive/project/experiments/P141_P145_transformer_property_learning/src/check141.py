"""Small real-checkpoint CPU regression, causal and gradient tests before any updates."""
from collections import Counter
from time import perf_counter

import torch

from p141core import DATA, MAN, SUB, P, V4, SOURCE_SPLIT, gzip_rows, read, save, sha
from model141 import BOS, EventModel, PAD, batch, event_forward, event_ids, native_dual, nll, preference_logprob, preference_loss, rank_forward, rank_loss, sequence


def grads(model,parameter):
    g=dict(model.named_parameters())[parameter].grad
    assert g is not None and torch.isfinite(g).all() and g.abs().sum()>0
    return float(g.norm())


def main():
    torch.set_num_threads(1)
    torch.manual_seed(14142)
    ck=read(MAN/"baseline_checkpoints.json")["dual"][0]
    start=perf_counter()
    proposals=list(gzip_rows(DATA/"T01_queries.jsonl.gz"))
    A=list(gzip_rows(DATA/"dataset_A_snapshot.jsonl.gz"))
    index={r["id"]:r for r in A}
    target=min((r for r in proposals if r["split"]=="Train"),key=lambda r:len(index[r["id"]]["seq"]))
    row=index[target["id"]]|target
    model=native_dual(ck).eval()
    xs,ys,cs,ss,*_=batch([row],"cpu")
    z,l,*_=model(xs,ys,prop=cs,sym=ss)
    lf,_=nll(z,ys)
    assert torch.equal(l,lf.sum()/(ys.ne(PAD).sum()))
    # Suffix change may never change earlier hidden/logit values.
    xx=xs.clone()
    k=xs.shape[1]//2
    xx[0,k:]=(xx[0,k:]+1)%z.shape[-1]
    r=model(xx,prop=cs,sym=ss)[0]
    torch.testing.assert_close(z[:,:k],r[:,:k],atol=2e-6,rtol=1e-6)
    builder={}
    for arm in ("T01_MLE","T01_NCE","T01_Fixed","T01_Continuous"):
        model.zero_grad(set_to_none=True)
        l,s=rank_forward(model,[row],"cpu",arm)
        assert bool(torch.isfinite(l))
        l.backward()
        builder[arm]={"loss":float(l),"property_gradient":grads(model,"prop_nn.weight"),"tokens":s["tokens"]}
    d=torch.tensor([[0.,1.1,2.4]])
    v=torch.tensor([[-2.,-2.,-2.]],requires_grad=True)
    rank_loss(v,d,"T01_Continuous").backward()
    assert v.grad[0,0]<0 and v.grad[0,2]>0
    zero={}
    for arm in ("T02_MLE","T02_K2","T02_Fixed","T02_Event"):
        model.zero_grad(set_to_none=True)
        m=EventModel(model,arm).eval()
        value,metrics=event_forward(m,[row],"cpu")
        value.backward()
        tag={"T02_K2":"context.attn.proj.weight","T02_Fixed":"fields.0.weight","T02_Event":"fields.0.weight"}.get(arm)
        top=grads(m,tag) if tag else None
        zero[arm]={"loss":float(value),"grad_backbone":grads(m,"base.blocks_1.0.attn.query.weight"),
                   "grad_aux":top,"labels":metrics["aux_targets"]}
    assert zero["T02_Event"]["labels"]==zero["T02_Fixed"]["labels"]>0
    eventstat=Counter()
    for i,r in enumerate(gzip_rows(DATA/"dataset_B_events.jsonl.gz")):
        if i>=2048:break
        role,event,fix,allowed,spans=event_ids(sequence(r["seq"]))
        eventstat["structures"]+=1
        eventstat["positions"]+=len(role)
        eventstat["ambiguous_next_token"]+=sum(len(x)>1 for x in allowed)
        eventstat["label_positions"]+=len(spans)
        eventstat["event_fields_vs_fixed_differ"]+=sum(tuple(a)!=tuple(b) for a,b in zip(event,fix,strict=True))
        eventstat.update("span="+str(x) for x in spans)
        eventstat.update("phase="+str(x) for x in role)
    assert eventstat["event_fields_vs_fixed_differ"]>0 and eventstat["span=1"]>0 and eventstat["span=2"]>0

    pref=min((r for r in gzip_rows(DATA/"dataset_C_preferences_v2.jsonl.gz") if r["fold"]=="Train"),
             key=lambda q:len(q["chosen_text"])+len(q["rejected_text"]))
    model.zero_grad(set_to_none=True)
    val,length=preference_logprob(model,[pref],"cpu")
    ref=val.detach().clone()
    p3={}
    for mode in ("T03_MLE","T03_SFT","T03_RWSFT","T03_DPO","T03_Weighted"):
        l,acc=preference_loss(val,length,ref,[pref],mode)
        if mode in ("T03_DPO","T03_Weighted"):assert abs(float(l)-.69314718)<1e-6
        p3[mode]={"loss":float(l),"prefix_removed":len(pref["prompt"]),"legal_suffix_tokens":int(length.sum())}
    l.backward()
    p3["gradient"]=grads(model,"head.weight")
    assert not torch.cuda.is_initialized()
    assert sha(ck["path"])==ck["sha256"]
    save(MAN/"engineering_gate.json",dict(status="PASS",weight=ck["sha256"],native_mle_exact=True,future_token_causality=True,
        proto_T01=builder,proto_T02=zero,proto_T03=p3,events=eventstat,wall_s=perf_counter()-start,
        model_source_sha=sha(V4/"model.py"),cuda_initialized=False))
    print("engineering PASS",eventstat,flush=True)


if __name__=="__main__":
    main()
