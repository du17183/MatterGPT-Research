"""Frozen best-of-eight teacher audit and cluster-balanced SFT pilot."""
from collections import defaultdict,Counter
from pathlib import Path
import math
from time import perf_counter

import numpy as np
import torch
from torch.nn import functional as F
from pymatgen.core import Structure
from reference65 import matcher,pair
from select111 import take

from common256 import *
from attribution import substate,masks

SEED=25901
ARMS=("D1","KD2","KD3","KD4","KD5","KD6")

def sources():
    yield "P225",P225,P225/"data/discovery",P225/"P246_final_decision/SHA256SUMS"
    yield "P252",P255,P255/"data/eaml/discovery",P255/"P255_final_decision/SHA256SUMS"

def verify_source(src,base,scope,checks):
    lock={s.split("  ",1)[1]:s.split()[0] for s in checks.read_text().splitlines()}
    for p in ("raw.jsonl","pools_with_novelty.json","generation_receipt.json","evaluation/work/endpoint_records.json",
              "evaluation/work/geometry_receipt.json","evaluation/work/alignn/receipt.json"):
        a=scope/p
        h=lock["./"+a.relative_to(base).as_posix()]
        assert sha(a)==h,(src,a)
    return {str(scope/p):sha(scope/p) for p in ("raw.jsonl","pools_with_novelty.json","generation_receipt.json",
         "evaluation/work/endpoint_records.json")}

def logits_prob(net,r,subjects,labels):
    seq=subjects+[ar.EOS]
    stop=substate(seq)
    cond=(np.array([r["target_E"],r["target_B"]])-labels["loc"])/labels["scale"]
    prop=torch.tensor(cond[None],dtype=torch.float32)
    x=torch.tensor([[ar.BOS,*seq[:-1]]])
    raw=model_logits(net,x,prop)[0].double()
    y=torch.tensor(seq)
    allowed=masks([0],{0:stop},len(seq))[0]
    legal=raw.masked_fill(~allowed,-torch.inf).log_softmax(-1)
    ll=raw.log_softmax(-1)
    selected=np.arange(len(seq))
    q1=ll[selected,y].exp().numpy()
    q2=legal[selected,y].exp().numpy()
    assert np.isfinite(q2).all() and (q2>0).all()
    return dict(token_count=len(seq),norm_condition=cond.tolist(),full_prob=q1.tolist(),
       c2_prob=q2.tolist(),all_token_ids=seq,state=[dict(t=t,phase=z[0],nodes=z[1],
       uncovered=z[2],remaining=z[3],allowed=list(z[4])) for t,z in zip(seq,stop,strict=True)])

def selection_scores(rows0,dist,seed,target):
    n=len(rows0)
    ii=list(range(n))
    errors=np.array([abs(r["target_E"]-r["eform"])/.35 + abs(r["target_B"]-r["gap"])/.50 for r in rows0])
    rb=sorted(ii,key=lambda i:(errors[i],rows0[i]["stable_id"]))
    base_weights=np.exp(-np.minimum(errors,8.))
    cluster_n=Counter(r["within_pool_cluster"] for r in rows0)
    weights=np.array([base_weights[j]/cluster_n[rows0[j]["within_pool_cluster"]] for j in ii])
    weights=.90*weights/weights.sum()+.10/n
    quality=sorted(ii,key=lambda j:(not rows0[j]["relax"],-rows0[j]["selected_min_distance"],rows0[j]["stable_id"]))
    t4,traces=take(rows0,dist,"D4",min(4,n),seed,target)
    return dict(random=ii,property_rank=rb,reasonable=quality,d4=t4,d4_trace=traces,
           weights=weights.tolist(),effective=float(1/(weights*weights).sum()))

def audit():
    start(3)
    lock()
    began=perf_counter()
    label,_=conditions()
    m=matcher()
    teacher=ar.load(CP,"cpu")
    archived={}
    training_rows=[]
    manifests=[]
    rule_rows=[]
    lineages={}
    eligible_pools=0
    code_cost=[]
    all_pool_seconds=0.
    with torch.inference_mode():
        for src,base,scope,hashes in sources():
            lineages.update(verify_source(src,base,scope,hashes))
            raw={r["row_id"]:r for r in map(json.loads,(scope/"raw.jsonl").open()) if r["arm"]=="B1"}
            ep={r["row_id"]:r["geometry"] for r in load(scope/"evaluation/work/endpoint_records.json") if r["arm"]=="B1"}
            assert len(raw)==len(ep)==96
            gen=next(a for a in load(scope/"generation_receipt.json")["arms"] if a["arm"]=="B1")
            geom=load(scope/"evaluation/work/geometry_receipt.json")
            group=geom["arm_wall"]["discovery:B1"]
            align=load(scope/"evaluation/work/alignn/receipt.json")
            code_cost.append(dict(source=src,requests=96,gen_s=gen["wall_s"],recon_incremental_s=group["wall_s"],
                        recon_jobs=group["executed"],nominal_alignn_alloc_s=align["wall_s"]*group["requested_geometries"]/max(1,align["n"])))
            pool=[z for z in load(scope/"pools_with_novelty.json") if z["policy"]=="B1"]
            assert len(pool)==12
            for z in pool:
                keep=[]
                selected=[]
                for j,q in enumerate(z["rows"]):
                    rr=raw[q["id"]]
                    oo=ep[q["id"]]
                    assert rr["checkpoint_sha"]==sha(CP)
                    r=dict(stable_id=src+":"+q["id"],target=src+":"+z["target_id"],draw=rr["draw_index"],
                        source=src,source_request=q["id"],target_E=q["target"],target_B=q["reference_gap"],
                        sampling_seed=rr["sampling_seed"],reconstruction_seed=rr["reconstruction_seed"],
                        raw_slices=rr["raw_slices"],reasonable=q["valid"],native=rr["native_pass"],c2=rr["c2_pass"],
                        property_proxy="ALIGNN dual; D4 additionally uses frozen P0 quality",eform=q["eform"],gap=q["gap"],
                        cif=q["cif"],cif_sha=q["cif_sha"],structure_sha=q["geom_sha"],
                        within_pool_cluster=q.get("cluster",-1),novel=q.get("novel"),
                        P0_error=q["P0_error"],score=q["score"],valid=q["valid"],fingerprint=q["fingerprint"],
                        relax=q["relax"],joint=q["joint"],model_sha=rr["checkpoint_sha"])
                    reason=""
                    if not (q["valid"] and rr["native_pass"] and rr["c2_pass"] and rr["terminal"]=="EOS"
                            and q["eform"] is not None and q["gap"] is not None):
                        reason="failed or incomplete source"
                    else:
                        jpath=Path(oo["structure_json"])
                        assert sha(jpath)==q["geom_sha"] and sha(Path(q["cif"]))==q["cif_sha"]
                        crystal=Structure.from_dict(load(jpath))
                        c=crystal.composition.reduced_formula
                        bucket=archived.setdefault(c,[])
                        previous=[]
                        reason_one=False
                        for old_id,old_crystal in bucket:
                            yes,one=pair(m,old_crystal,crystal)
                            if yes:
                                previous.append(old_id)
                            if one:
                                reason_one=True
                        if len(previous)>1 or reason_one:
                            reason="ambiguous global E3 equivalence"
                        elif previous:
                            reason="existing E3:"+previous[0]
                        else:
                            bucket.append((r["stable_id"],crystal))
                            r["equivalence_id"]=key("E3 frozen representatives",r["stable_id"],r["structure_sha"])
                            keep.append(j)
                            selected.append(r)
                    manifests.append(dict(r,eligible=not reason,failure_or_duplicate=reason,
                         equivalence_id=r.get("equivalence_id",""),has_probability_replay=not reason))
                    if not reason:
                        pp=logits_prob(teacher,r,rr["tokens"],label)
                        r.update(pp)
                if len(keep)<3:
                    continue
                d=np.asarray(z["distance"])[np.ix_(keep,keep)]
                for j,r in enumerate(selected):
                    r["selected_min_distance"]=min((float(d[j,i]) for i in range(len(d)) if i!=j),default=0.)
                one=selection_scores(selected,d,z["seed"],z["target_id"])
                for j,r in enumerate(selected):
                    weight=one["weights"][j]
                    r.update(weight=weight,in_D4=j in one["d4"],property_rank=one["property_rank"].index(j))
                eligible_pools+=1
                training_rows.append(dict(target=selected[0]["target"],items=selected,rules=one))
                for name,ids in (("T0",one["random"]),("T1",one["property_rank"][:1]),
                              ("T2",one["reasonable"][:1]),("T3",list(range(len(selected)))),("T4",one["d4"])):
                    weights=np.asarray(one["weights"])[ids] if name=="T3" else np.ones(len(ids))
                    weights=weights/weights.sum()
                    chosen=[selected[i] for i in ids]
                    es=float(np.sum(weights*np.array([abs(v["eform"]-v["target_E"]) for v in chosen])))
                    bs=float(np.sum(weights*np.array([abs(v["gap"]-v["target_B"]) for v in chosen])))
                    joint=float(np.sum(weights*np.array([v["joint"] for v in chosen])))
                    rule_rows.append(dict(target=selected[0]["target"],rule=name,eligible_n=len(selected),
                        selected_n=len(ids),eform_mae=es,gap_mae=bs,joint=joint,
                        geometry_distance=float(np.sum(weights*np.array([v["selected_min_distance"] for v in chosen]))),
                        selected=[v["stable_id"] for v in chosen],weight=weights.tolist()))
    assert len(manifests)==192
    write_csv(K/"P259_Teacher_Data_Manifest.csv",manifests)
    write_csv(K/"P259_Teacher_Selection_Results.csv",rule_rows)
    dump(K/"teacher_candidates_with_probs.json",training_rows)
    dump(K/"teacher_data_gate.json",dict(go=eligible_pools>=16,eligible_pools=eligible_pools,all_pools=24,
        raw_requests=len(manifests),eligible_rows=sum(r["eligible"] for r in manifests),
        pilot_trainage=sum(len(r["items"]) for r in training_rows),
        source_SHA=lineages,teacher_cost=code_cost,same_eval_warning=True,
        seconds=perf_counter()-began,no_generated_teacher_requests=0))
    print("teacher grade",eligible_pools,"eligible target pools",flush=True)

def pass_schedule(sets,rng,batches):
    order=[]
    while len(order)<batches*8:
        order.extend(rng.permutation(len(sets)).tolist())
    return np.array(order[:batches*8]).reshape(-1,8)

def draw(pool,arm,rng):
    entries=pool["items"]
    if arm=="KD2":
        return entries[int(rng.integers(len(entries)))]
    if arm=="KD3":
        return entries[pool["rules"]["property_rank"][0]]
    if arm=="KD4":
        return entries[int(rng.choice(pool["rules"]["d4"]))]
    if arm=="KD5":
        return entries[int(rng.choice(len(entries),p=pool["rules"]["weights"]))]
    if arm=="KD6":
        return entries[int(rng.choice(len(entries),p=pool["rules"]["weights"][1:]+pool["rules"]["weights"][:1]))]
    raise ValueError(arm)

def generate_training_inputs(toks,conds):
    n=max(map(len,toks))
    x=torch.tensor([[ar.BOS,*s[:-1],*([ar.EOS]*(n-len(s)))] for s in toks])
    y=torch.tensor([[*s,*([-100]*(n-len(s)))] for s in toks])
    return x,y,torch.tensor(conds,dtype=torch.float32)

def training():
    lock()
    assert not load(C/"P258_gate.json")["go"] and load(K/"teacher_data_gate.json")["go"]
    start(4)
    began=perf_counter()
    sets=load(K/"teacher_candidates_with_probs.json")
    schedule=pass_schedule(sets,np.random.default_rng(SEED),96)
    tracks={}
    for a in ARMS[1:]:
        rng=np.random.default_rng(SEED)
        tracks[a]=[[draw(sets[i],a,rng) for i in ii] for ii in schedule]
    label,prop=conditions()
    tokens,ln=ar.token_data()
    support=defaultdict(list)
    for i in label["Train"]:
        support[int(ln[i])].append(int(i))
    sized=sorted(support)
    # Canonical anchor matches the KD5 exposure length exactly where supported.
    rng=np.random.default_rng(SEED)
    tracks["D1"]=[]
    for batch in tracks["KD5"]:
        rows=[]
        for a in batch:
            n=len(a["all_token_ids"])
            best=min(sized,key=lambda j:(abs(j-n),j))
            j=int(rng.choice(support[best]))
            rows.append(dict(all_token_ids=tokens[j,:ln[j]].tolist(),norm_condition=prop[j].tolist(),stable_id=j))
        tracks["D1"].append(rows)
    KD.mkdir()
    dest=KD/"training"
    dest.mkdir()
    details={}
    plan=[]
    from apcl import estimate_forward
    for arm,batches in tracks.items():
        t0=perf_counter()
        model=ar.load(CP,"cpu").train()
        torch.manual_seed(SEED)
        op=torch.optim.AdamW(model.parameters(),lr=2e-4)
        curve=[]
        for p,bb in enumerate(batches,1):
            x,y,c=generate_training_inputs([r["all_token_ids"] for r in bb],[r["norm_condition"] for r in bb])
            q=model_logits(model,x,c)
            loss=F.cross_entropy(q.transpose(1,2),y)
            op.zero_grad(set_to_none=True)
            loss.backward()
            norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
            assert torch.isfinite(norm)
            op.step()
            curve.append(dict(step=p,loss=float(loss.detach()),grad_norm=float(norm),token_exposure=int((y!=-100).sum()),
                              estimate_FLOPs=3*estimate_forward(len(bb),x.shape[1])))
            plan.append(dict(arm=arm,step=p,example_ids=[r["stable_id"] for r in bb]))
            if p in (32,64,96):
                loc=dest/(f"{arm}.pt" if p==96 else f"{arm}_step{p}.pt")
                torch.save(campaign.Predictor(arm,model).state_dict(),loc)
        write_csv(dest/f"{arm}_learning.csv",curve)
        details[arm]=dict(steps=96,struct_slots=96*8,distinct=len({r["stable_id"] for b in batches for r in b}),
            tokens=sum(r["token_exposure"] for r in curve),est_FLOPs=sum(r["estimate_FLOPs"] for r in curve),
            params=sum(v.numel() for v in model.parameters()),seconds=perf_counter()-t0,
            checkpoint_sha=sha(loc))
        print(arm,details[arm],flush=True)
    dump(K/"locked_kd_training_schedule.json",plan)
    dump(dest/"receipt.json",dict(arms=details,seed=SEED,cpu_seconds=perf_counter()-began,
       device="CPU",no_repeats_counted_as_independent=True))

def generate():
    lock()
    start()
    targets=panel("P259 fresh test for teacher",load(C/"P258_Generation_Targets.json"))
    dump(K/"P259_new_targets.json",targets)
    campaign.DATA=KD
    campaign.ARMS=("B1",*ARMS)
    for a in campaign.ARMS:
        campaign.generate(a,targets)
    campaign.combine()

if __name__=="__main__":
    import sys
    {"audit":audit,"train":training,"generate":generate}[sys.argv[1]]()
