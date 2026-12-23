"""Read P86 development C2 trajectories and compute a small frozen CPU probe."""
from collections import Counter,defaultdict
import json

import numpy as np
import torch
from probability_audit import (OUT,EX,STAGE,PHASES,STOI,BOS,EOS,IDS,WINDOW,VOC,Grammar,Masks,Prefix,
    teacher, legal, branch_states, gather, probs, sort_ids, compare, content_id, write_csv, write_json, sha, TEACHER)


def main():
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    source=EX/"P86_large_scale_transformer_innovation_search/dev/generation/K2-s2000"
    receipts=json.loads((source/"done.json").read_text())
    route={}
    entries=[]
    for start in (0,20,40,60):
        f=source/f"block_{start:03}.json"
        blob=json.loads(f.read_text())
        assert blob["weight_sha"]==receipts["weight_sha"]
        route[str(f)]=sha(f)
        entries.extend(blob["records"])
    g=Grammar(STOI)
    masks=Masks(g)
    bad=Counter()
    possible=defaultdict(list)
    seen=set()
    for row in entries:
        assert row["arm"]=="C2" and row["weight_sha"]==receipts["weight_sha"]
        if not row["valid_envelope"] or not row["eos_prefix_legal"] or row["readout_status"]!="OK":
            bad["source_not_admissible"]+=1
            continue
        sliced=row["slices_first_eos"]
        if sliced in seen:
            bad["duplicate_exact_sequence"]+=1
            continue
        seen.add(sliced)
        content=row["token_ids"][:row["first_eos"]+1]
        if content[-1]!=EOS or " ".join(IDS[i] for i in content[:-1])!=sliced:
            bad["raw_content_identity"]+=1
            continue
        seq=[BOS,*content]
        state=Prefix(g)
        trace=[]
        for t,token in enumerate(content):
            options=legal(state,WINDOW-t,masks)
            if token not in options:
                bad["outside_native_c2_replay"]+=1
                break
            phase=state.phase
            if phase=="atoms":
                phase="atoms_declare" if IDS[token] in g.elements else "atoms_first_endpoint"
            elif phase=="edge":
                phase="edge_eos_allowed" if EOS in options else "edge_eos_forbidden"
            if phase in PHASES and WINDOW-t>=2:
                trace.append((phase,t,options))
            state.append(IDS[token])
        else:
            assert state.phase=="ended"
            for phase,t,options in trace:
                k=content_id((phase,row["request_id"],t))
                possible[phase].append((k,row,seq,t,options))
    chosen,used=[],set()
    for phase in PHASES:
        n=0
        for _,row,seq,t,options in sorted(possible[phase],key=lambda x:x[0]):
            if row["request_id"] in used:
                continue
            used.add(row["request_id"])
            chosen.append((phase,row,seq,t,options))
            n+=1
            if n==2:
                break
    lock=json.loads((OUT/"manifests/execution_lock.json").read_text())
    assert sha(TEACHER)==lock["teacher_sha256"]
    m=teacher()
    out=[]
    meta=[]
    with torch.inference_mode():
        for phase,row,seq,t,options in chosen:
            state=Prefix(g)
            prefix=seq[:t+1]
            for token in prefix[1:]:
                state.append(IDS[token])
            energy=row["condition"]["formation_energy_per_atom"]
            system=row["target_system"]
            p1=probs(gather(m,[(prefix,energy,system)],1)[0][0],options)
            branches=branch_states(state,options,WINDOW-t,masks)
            order=[i for i in sort_ids(p1) if p1[i]>0]
            logits,_=gather(m,[(prefix+[int(i)],energy,system) for i in order if i!=EOS],32)
            it=iter(logits)
            q=np.zeros(VOC)
            cut=np.zeros(VOC)
            mass=0.
            for j,i in enumerate(order):
                if i==EOS:
                    dist=np.zeros(VOC)
                    dist[EOS]=1.0
                else:
                    dist=probs(next(it),branches[i][1])
                q+=p1[i]*dist
                if j<4:
                    cut+=p1[i]*dist
                    mass+=p1[i]
            assert abs(q.sum()-1)<1e-10
            out.append(dict(phase=phase,request=row["request_id"],t=t,first_branches=len(order),
                top4_mass=mass,**compare(q,cut/mass,mass),
                energy=energy,crystal_system=system,prefix=json.dumps(prefix),
                sampled_first=seq[t+1],sampled_second=seq[t+2] if t+2<len(seq) else "",
                source_checkpoint=row["weight_sha"],teacher_checkpoint=lock["teacher_sha256"]))
            meta.append(q)
    write_csv(STAGE/"P86_dev_supplementary_replay.csv",out)
    np.savez_compressed(STAGE/"P86_dev_exact_supplementary.npz",q=np.stack(meta))
    write_json(STAGE/"P86_dev_replay_receipt.json",dict(prior_samples=len(entries),excluded=dict(bad),
        audited=len(out),layer_counts=dict(Counter(x["phase"] for x in out)),source_paths=route,
        teacher_sha256=lock["teacher_sha256"],cuda_initialized=torch.cuda.is_initialized()))
    print("Historical dev generation only:",len(entries),len(out),dict(bad),flush=True)
    assert not torch.cuda.is_initialized()


if __name__=="__main__":
    main()
