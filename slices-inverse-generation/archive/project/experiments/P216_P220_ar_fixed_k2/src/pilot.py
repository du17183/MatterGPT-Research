"""Produce a locked candidate bank, with missing branches represented as slots."""
import json
import os
import sys
from time import perf_counter
import numpy as np
import torch
import ar
from assets import CP, P195, ROOT, CHECKPOINT_SHA, assert_inputs, read, write
from branch import BOUNDARIES, Decoder, Request, digest, sha

POLICY = ROOT/"manifests"
D = ROOT/"data"


def admission(scope):
    if scope not in ("validation","discovery"):
        raise ValueError(scope)
    if read(ROOT/"P217_autoregressive_branch_implementation/cpu_gate.json")["status"]!="PASS":
        raise ValueError("CPU gate failed")
    lock=read(POLICY/"identities.json")
    checked=lock["sources"] | read(POLICY/"frozen_eval_lock.json")
    for file,h in checked.items():
        if sha(file)!=h:
            raise ValueError(f"Frozen input changed: {file}")
    assert sha(POLICY/"targets.json")==lock["targets_sha"]
    assert sha(POLICY/"pilot_prereg.md")==lock["policy_sha"]
    assert_inputs()
    assert torch.cuda.device_count()==1 and "H20" in torch.cuda.get_device_name(0)
    assert os.environ["CUDA_VISIBLE_DEVICES"]==os.environ["P218_GPU_UUID"]
    return read(POLICY/"targets.json")[scope],lock


def proposals(t, strategy, scope, train, box):
    ref = np.asarray(t["cond"])
    delta = np.array([.15,.15])
    if strategy=="random":
        angle=np.random.default_rng(int(digest(["negative",scope,t["id"]])[:16],16)).uniform(0,2*np.pi)
        delta=np.linalg.norm(delta)*np.array([np.cos(angle),np.sin(angle)])
    if strategy=="same":
        delta*=0.
    for sign in (1,-1):
        pos=ref+sign*delta
        yield tuple(pos),bool((pos>=box["low"]).all() and (pos<=box["high"]).all()
                               and (np.linalg.norm(train-pos,axis=1)<=.25).sum()>=8)


def failure(key, cond, reason):
    return dict(path=key,proposal_cond=list(cond),tokens=[],token_trace=[],native_pass=False,c2_pass=False,
                terminal=reason,status="REJECTED",raw_slices="",work={},shared_tokens=0,
                generation_share_s=0.,endpoint_check_s=0.,snapshots={})


@torch.inference_mode()
def device_parity(dec):
    # Reuse only a frozen engineering condition. Neither panel has been read out.
    trace = read(ROOT/"P217_autoregressive_branch_implementation/engineering_traces_not_pilot.json")
    cond = tuple(trace["c0"]["proposal_cond"])
    key = "P218-H20-engineering-device-check"
    C0, snapshots, accounting = dec.run([Request(key,cond,capture=("first_edge",))])
    if "first_edge" not in snapshots[0]:
        raise RuntimeError("Engineering cache boundary not available on this device")
    snap = snapshots[0]["first_edge"]
    X = torch.tensor([[ar.BOS,*snap.tokens]],device=dec.device)
    Sym = torch.zeros(1,7,device=dec.device)
    z = dec.model(X,prop=torch.tensor([cond],device=dec.device),sym=Sym)[0][0,-1]
    diff = float((z - snap.logits).abs().max())
    if not np.isfinite(diff) or diff>2e-5:
        raise RuntimeError(f"GPU dense-prefix logits error {diff}")
    resume,_,res_cost = dec.run([Request(key,cond,snapshot=snap)])
    if resume[0]["tokens"]!=C0[0]["tokens"] or resume[0]["token_trace"]!=C0[0]["token_trace"]:
        raise RuntimeError("GPU same-condition restore is not exact")
    delta = (cond[0]+.15,cond[1]-.15)
    shifted,_,pf_cost = dec.run([Request(key,delta,snapshot=snap)])
    fresh,_,fresh_cost = dec.run([Request(key,delta,prefix=snap.tokens)])
    if shifted[0]["tokens"]!=fresh[0]["tokens"] or shifted[0]["token_trace"][len(snap.tokens):]!=fresh[0]["token_trace"]:
        raise RuntimeError("GPU changed-condition prefill differs from fresh path")
    return dict(dense_logits_max_error=diff,reference=accounting,cache_resume=res_cost,
                recondition=pf_cost,fresh_recondition=fresh_cost)


def run(scope):
    start=perf_counter()
    panel,lock=admission(scope)
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    dec=Decoder(ar.load(CP,"cuda:0"))
    labels=np.load(P195/"data/labels.npz")
    train=(labels["y"][labels["Train"]]-labels["loc"])/labels["scale"]
    strategy_lock=read(POLICY/"strategy_lock.json") if scope=="discovery" else None
    boundary=tuple(BOUNDARIES) if strategy_lock is None else (strategy_lock["boundary"],)
    methods=("same","offset") if strategy_lock is None else ("same","offset","random")
    out=D/scope
    out.mkdir()
    all_receipts=[]
    write(out/"gpu_device_parity.json",device_parity(dec))
    torch.cuda.reset_peak_memory_stats()
    with (out/"raw.jsonl").open("x",buffering=1) as stream:
        for t in panel:
            target = t["id"]
            name=f"P218:{scope}:{target}"
            pool = []
            ref=tuple(t["cond"])
            def append(tag, r):
                idx=len(pool)
                rid=f"{name}:{tag}"
                slices=r["raw_slices"] if r["status"]=="ACCEPTED" else ""
                atoms=[]
                for token in slices.split():
                    if token not in ar.C2.elements:
                        break
                    atoms.append(token)
                pool.append(r|dict(row_id=rid,target_id=target,task=scope,arm="bank",step=3000,
                    condition=dict(formation_energy_per_atom=t["e"]),reference_gap=t["b"],
                    target_system="UNKNOWN",prompt=[],slices=slices,logical_tokens=len(r["tokens"]),
                    composition=",".join(sorted(atoms)),atom_symbols=atoms,
                    sampling_seed=int(digest([scope,target])[:15],16),policy="default",
                    reconstruction_seed=int(digest(["P218 reconstruction",slices])[:15],16)%2**31,
                    completion_s=r["generation_share_s"],draw_index=idx,path_role=tag,checkpoint_sha=CHECKPOINT_SHA))
            def launch(req):
                r,s,c=dec.run(req)
                all_receipts.append(dict(target=target,paths=[q.key for q in req],**c))
                return r,s
            rec,snaps=launch([Request(name+":C0",ref,capture=boundary)])
            append("C0",rec[0])
            size=2 if scope=="validation" else 5
            for j in range(size):
                role=f"I{j+1}"
                r,_=launch([Request(name+":"+role,ref)])
                append(role,r[0])
            for gate in boundary:
                for strategy in methods:
                    for j,(xy,ok) in enumerate(proposals(t,strategy,scope,train,lock["labels_support"])):
                        role=f"{gate}:{strategy}:{j}"
                        key=f"{name}:{gate}:branch:{j}"
                        snap=snaps[0].get(gate)
                        r= failure(key,xy,"NO_SEMANTIC_BOUNDARY" if snap is None else "OUT_OF_SUPPORT")
                        if snap is not None and ok:
                            res,_=launch([Request(key,xy,snapshot=snap)])
                            r=res[0]
                        append(role,r)
            for r in pool:
                stream.write(json.dumps(r,allow_nan=False)+"\n")
            print(scope,target,len(pool),flush=True)
    write(out/"generation_receipt.json",dict(output_sha=sha(out/"raw.jsonl"),seconds=perf_counter()-start,
          cuda_peak_allocated_bytes=torch.cuda.max_memory_allocated(),
          cuda_peak_reserved_bytes=torch.cuda.max_memory_reserved(),cuda_device=torch.cuda.get_device_name(),
          checkpoint_sha=CHECKPOINT_SHA,execution=all_receipts))


if __name__=="__main__":
    run(sys.argv[1])
