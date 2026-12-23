"""Select targeted edits on frozen native failures and obtain actual geometry endpoints."""
from collections import Counter
from random import Random
from time import perf_counter
import sys
import torch
import numpy as np
from lab268 import *
from generation_pilots import reachable,graph_events

ROOT0=STAGES[272]/"endpoint_repair"
DEST=ROOT0/"discovery"
ARMS=("witness","random_edit","full_resample")

def support(ts):
    p=new_state();m=new_mask()
    for t,i in enumerate([*ts,EOS]):
        if i not in m.allowed_ids(p,WINDOW-t):return False
        p.append(TOKENS[i])
    return True

def finish(ts):
    if not support(ts):return False
    return bool(C2.native(" ".join(TOKENS[i] for i in ts)))

@torch.inference_mode()
def generation():
    frozen()
    torch.set_num_threads(4)
    a=[]
    for tag in ("dev","val","disc"):
        rows,_=dataset(tag)
        a.extend(r for r in rows if r["status"]=="EOS" and r["c2"] and not r["native"])
    assert a
    DEST.mkdir(parents=True)
    M=ar.load(CP,"cpu").eval()
    props,_=conditions()
    data=[]
    diag=[]
    neg=[]
    t0=perf_counter()
    for j,r in enumerate(a):
        toks=r["tokens"]
        parsed=graph_events(toks)
        assert parsed
        _,labels,edges=parsed
        salt=SEED+int(campaign.key("native repair",r["row_id"])[:8],16)
        selector=Random(salt)
        prop=torch.tensor((np.array(r["condition"])-props["loc"])/props["scale"],dtype=torch.float32).reshape(1,2)
        m=new_mask()
        pos=[i for i in range(len(toks)-1,max(0,len(toks)-9)-1,-3)
             if state_at(toks[:i]).phase=="image"]
        if not pos: raise ValueError("missing image at otherwise fully parsed terminal")
        c={}
        for i in pos:
            S=state_at(toks[:i])
            a1=m.allowed_ids(S,WINDOW-i)
            c[i]=[x for x in a1 if x!=toks[i]]
        for i in (pos[0],len(toks)):
            h=len(toks)-i+1
            s=state_at(toks[:i]);u0,n0=reachable(s,h,"bfs",256);u1,n1=reachable(s,h,"bounded",256)
            assert "UNKNOWN" in (u1,u0) or u1==u0
            neg.append(dict(source=r["source"],target=r["target"],row_id=r["row_id"],h=h,
                            oracle=u0,pruned=u1,bfs_nodes=n0,bounded_nodes=n1))
        rid=f"{r['source']}:{r['row_id']}"
        for method in ARMS:
            t=perf_counter()
            tried=0;calls=0;position=None
            seq=list(toks)
            if method=="witness":
                for i,opts in c.items():
                    viable=[]
                    for v in opts:
                        trial=toks[:i]+[v]+toks[i+1:]
                        tried+=1
                        if finish(trial):
                            viable.append(v)
                    if viable:
                        position=i
                        xx=torch.tensor([[ar.BOS,*toks[:i]]])
                        raw=M(xx,prop=prop,sym=prop.new_zeros((1,7)))[0][0,-1].tolist()
                        chosen=max(viable,key=lambda q:(raw[q],-q))
                        seq[i]=chosen;calls=1
                        break
            elif method=="random_edit":
                position=selector.choice(pos)
                seq[position]=selector.choice(c[position])
                tried=1
            else:
                rr=ar.generate(M,prop,None,True,"P272 full reroll "+rid)[0]
                seq=rr["tokens"]
                calls=rr["forward_calls"];tried=1
            native=finish(seq)
            text=" ".join(TOKENS[i] for i in seq)
            atoms=[]
            state=new_state()
            for i in seq:
                state.append(TOKENS[i])
                if state.phase=="atoms" and TOKENS[i] in C2.elements:atoms.append(TOKENS[i])
            if method=="full_resample":native=native and rr["stop"]=="EOS"
            run=dict(row_id=f"{rid}:{method}",target_id=rid,draw_index=0,arm=method,step=0,
               condition=dict(formation_energy_per_atom=r["condition"][0]),reference_gap=r["condition"][1],
               target_system="UNKNOWN",atom_symbols=atoms,composition=",".join(sorted(atoms)),
               slices=text if native else "",raw_slices=text,logical_tokens=len(seq),tokens=seq,prompt=[],
               sampling_seed=salt, policy=method,status="ACCEPTED" if native else "REJECTED",
               native_pass=native,c2_pass=support(seq),reconstruction_seed=int(campaign.key("P272 P96",text)[:8],16)%2**31,
               completion_s=perf_counter()-t,terminal=rr["stop"] if method=="full_resample" else "EOS")
            data.append(run)
            diag.append(dict(original=r["row_id"],original_target=r["target"],source=r["source"],failed_case=rid,
                         method=method,row_id=run["row_id"],model_forwards=calls,native_candidates=tried,
                         position=position,retained_prefix=0 if method=="full_resample" else position,
                         native_success=native,decoded_cpu_s=run["completion_s"],scope="selection on native-failed subset"))
    path=DEST/"raw.jsonl"
    with path.open("x") as f:
        for r in data: f.write(json.dumps(r,allow_nan=False)+"\n")
    save(DEST/"generation_receipt.json",dict(output_sha=sha(path),requests=len(data),model_sha=sha(CP),
        device="CPU",forwards=sum(r["model_forwards"] for r in diag),seconds=perf_counter()-t0))
    table(STAGES[272]/"repair_attempts.csv",diag)
    table(STAGES[269]/"real_negative_controls.csv",neg)

def evaluate(phase):
    # Do not import lab268 from ALIGNN's environment. Use separate process below.
    import evaluation
    evaluation.D=ROOT0
    if phase=="geometry":evaluation.run_geometry("discovery",4)
    elif phase in ("p0","alignn"):evaluation.proxy("discovery",phase)
    elif phase=="metrics":
        import metrics111
        metrics111.D=ROOT0
        metrics111.prepare("discovery")
    else: raise ValueError(phase)

if __name__=="__main__":
    if sys.argv[1]=="generate":
        generation()
    else:evaluate(sys.argv[1])
