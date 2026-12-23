"""Regenerate exactly one periodic edge using the existing causal source KV."""
from copy import copy
from hashlib import sha256
from time import perf_counter

import torch

from locations import read,save
from periodic import Graph,c2,G,MASKS,Prefix,ITOS,STOI,orient,position
from pool_selection import publish


def lane_view(packed,lane):
    view=copy(packed)
    view.capacity=1
    view.cache=[t[:,:,lane:lane+1] for t in packed.cache]
    view.slots=[0]
    return view


def target_position(graph,row,lane):
    seed=int(sha256(f"{row['sampling_seed']}:{lane}".encode()).hexdigest()[:15],16)
    return position(graph,seed)


def options(mask,state,used,count):
    allowed=set(mask.allowed_ids(state,415-count))-{STOI["<"]}
    if state.phase=="image":
        allowed={v for v in allowed if orient(state.u,state.v,ITOS[v]) not in used}
    return sorted(allowed)


def make_candidate(graph,pos,get_logits,mask=MASKS):
    words=graph.slices().split()
    cut=len(graph.header)+len(graph.nodes)+3*pos
    prefix=words[:cut]
    blocked={graph.normalized_edge(i) for i in range(len(graph.edges))}
    state=Prefix(mask.g)
    for w in prefix:
        state.append(w)
    assert state.phase=="edge" and pos>0
    replaced=[]
    steps=[]
    for _ in range(3):
        choices=options(mask,state,blocked,len(prefix)+len(replaced))
        if not choices:
            return dict(reason="NO_ALTERNATIVE",position=pos,forward_calls=len(steps),choices=steps,prefix_tokens=len(prefix))
        logits=get_logits(prefix+replaced)
        v=choices[int(logits[choices].argmax())]
        selected=ITOS[v]
        steps.append(dict(legal=len(choices),chosen=selected))
        state.append(selected)
        replaced.append(selected)
    text=" ".join(prefix+replaced+words[cut+3:])
    decision=dict(position=pos,forward_calls=3,choices=steps,prefix_tokens=len(prefix),proposed_slices=text)
    if not c2(text,forced_initial=True):
        return dict(decision,reason="C2_REJECT")
    updated=Graph.parse(text)
    assert updated.normalized_edge(pos) not in blocked and updated.nodes==graph.nodes
    if updated.quotient()==graph.quotient():
        return dict(decision,reason="EQUIVALENT_GRAPH")
    return dict(decision,reason="READY_NATIVE")


def cached_logits(view,prefix,device):
    # Position p writes exactly p+1 in the two causal cache streams.
    # Source positions at smaller depth are live, and later cells are outside the slice.
    return view.step(len(prefix),torch.tensor([[STOI[prefix[-1]]]],device=device))[0,0]


@torch.inference_mode()
def regenerate(device,rows,stats):
    begin=perf_counter()
    out=[]
    for lane in (0,1):
        row=rows[lane]
        initial=dict(source=lane,destination=lane+4,accepted=False,forward_calls=0,prefix_tokens=0)
        if row["status"]!="EOS":
            out.append(dict(initial,reason="SOURCE_UNAVAILABLE"))
            continue
        g=Graph.parse(row["slices"])
        if len(g.edges)<2:
            out.append(dict(initial,reason="SOURCE_UNAVAILABLE"))
            continue
        pos=target_position(g,row,lane)
        view=lane_view(device.kv,lane)
        out.append({**initial,**make_candidate(g,pos,lambda p:cached_logits(view,p,"cuda"))})
    device.d.hidden.clear()
    stats.update(teacher_attempts=out,full_proposals=4,teacher_seconds=perf_counter()-begin,
                 teacher_forward_calls=sum(r["forward_calls"] for r in out),
                 prefix_reused_token_positions=sum(r["prefix_tokens"] for r in out if r["forward_calls"]),
                 prefix_recomputed_token_positions=sum(bool(r["forward_calls"]) for r in out))
    return out


def decide_reserved(rows,selected):
    if any(rows[i].get("edited",False) for i in selected):
        return selected,None
    keep=selected[:2]
    used={Graph.parse(rows[i]["slices"]).quotient() for i in keep if rows[i]["native_parse"]}
    for i,row in enumerate(rows):
        if not row.get("edited",False) or not row["native_parse"] or i in selected:
            continue
        g=Graph.parse(row["slices"])
        if g.shape()[1:]==(1,3) and g.quotient() not in used:
            # Compare with the displaced candidate too. Reordering an equivalent
            # reconstructed input is not evidence of using a novel edit.
            displaced=rows[selected[2]]
            if displaced["native_parse"] and Graph.parse(displaced["slices"]).quotient()==g.quotient():
                continue
            return [*keep,i],dict(inserted=i,displaced=selected[2])
    return selected,None


def finalize(rows,stats,validator,out,pool,arm):
    start=perf_counter()
    records=stats["teacher_attempts"]
    ready=[]
    for r in records:
        if not rows[r["source"]]["native_parse"]:
            r["reason"]="SOURCE_NATIVE_REJECT" if rows[r["source"]]["status"]=="EOS" else r["reason"]
        elif r["reason"]=="READY_NATIVE":
            ready.append(r)
    flags=validator.check([x["proposed_slices"] for x in ready])
    for r,flag in zip(ready,flags,strict=True):
        r.update(accepted=flag,reason="VALID_EDIT" if flag else "NATIVE_REJECT")
    for r in records:
        base=rows[r["source"]]
        i=r["destination"]
        rows.append(dict(base,draw=i,request_id=f"{base['target_id']}-{i}",
                         reconstruction_seed=int(base["sampling_seed"])+i,
                         slices=r["proposed_slices"] if r["accepted"] else base["slices"],
                         edited=r["accepted"],edit_source=r["source"],forward=0,tape_sha=None))
    old=publish(rows,stats,out,pool,"s0n6g1")
    ledger=out/"proposal-ledger"/f"{pool:03d}.json"
    record=read(ledger)
    separate=record["selected"]
    selected,reservation=decide_reserved(rows,separate) if arm=="a4" else (separate,None)
    stats.update(reservation=reservation,teacher_native_and_publish_s=perf_counter()-start)
    if reservation is None:
        return old
    for row in record["proposals"]:
        i=row["proposal_index"]
        row["kept_slot"]=selected.index(i) if i in selected else None
    record.update(selected=selected,unreserved=separate,reservation=reservation)
    temp=ledger.with_suffix(".tmp")
    save(temp,record)
    temp.replace(ledger)
    routed=[]
    for i,pick in enumerate(selected):
        row=record["proposals"][pick]
        routed.append(dict(row,proposal_request_id=row["request_id"],draw=i,
                           request_id=f"{row['target_id']}-{i}"))
    stats["native"]=sum(r["native_parse"] for r in routed)
    return routed
