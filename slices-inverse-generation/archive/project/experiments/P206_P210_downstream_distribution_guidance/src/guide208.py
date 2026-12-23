"""Freeze candidate choices, then generate a shared realization on the chosen slots."""
from collections import Counter, defaultdict
from time import perf_counter
import csv,json
import numpy as np
import torch
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold
from paths206 import D,R
from compose200 import Engine,cd,scoring_records,write_rows
from data189 import dump,seed,sha
from conditional import fail_guard
from train207 import Data,terms,mean_by_target
from prob207 import Encoder,inference

METHODS=tuple(f"G{j}" for j in range(8))
N=16
K=8
PAIRS={"G3":"MLP_V2","G4":"MLP_V3","G5":"MLP_V4"}


class Scoring:
    def __init__(self):
        self.data=Data(D/"union_dataset.json")
        self.spec=json.loads((R/"models/union/identity.json").read_text())
        assert self.spec["data_sha"]==sha(D/"union_dataset.json")
        tr=self.data.split["Train"]
        self.X=self.data.desc
        marked=tr[np.isfinite(self.data.prop[tr]).all(1)]
        self.ridge=Ridge(alpha=4.).fit(self.X[marked],self.data.prop[marked])
        self.residual=np.zeros_like(self.data.prop[marked])
        for a,b in GroupKFold(5).split(marked,groups=self.data.groups[marked]):
            m=Ridge(alpha=4.).fit(self.X[marked[a]],self.data.prop[marked[a]])
            self.residual[b]=self.data.prop[marked[b]]-m.predict(self.X[marked[b]])
        self.refs=self.data.desc[tr]
        self.ref_out={}
        for e in self.spec["selected"]:
            if e["style"]!="MLP" or e["variant"] not in ("V2","V3","V4"):continue
            net=Encoder("MLP",len(self.data.vocab)).eval()
            path=R/e["file"]
            assert sha(path)==e["sha"]
            net.load_state_dict(torch.load(path,weights_only=True,map_location="cpu"))
            self.ref_out.setdefault(e["variant"],[]).append(net)
        assert all(len(v)==2 for v in self.ref_out.values()) and len(self.ref_out)==3
        self.betas,self.strong=beta_lock()

    @torch.inference_mode()
    def compute(self,atoms,prop):
        assert len(atoms)==16 and all(len(v)>0 for v in atoms)
        vocab=self.spec["vocab"]
        ids={v:i for i,v in enumerate(vocab)}
        count=np.zeros((N,len(vocab)),np.float32)
        idx=np.zeros((N,20),int)
        nt=np.zeros((N,20),np.float32)
        y=np.array([prop]*N)
        z=(y-self.data.loc)/self.data.std
        for i,aa in enumerate(atoms):
            for j,(v,c) in enumerate(sorted(Counter(aa).items())):
                val=ids[v]
                count[i,val]=c
                idx[i,j]=val+1
                nt[i,j]=c
        n=count.sum(1)
        X=np.column_stack((count/n[:,None],n/20.,z))
        x=tuple(torch.from_numpy(v) for v in (count,idx,nt,z.astype(np.float32)))
        values={}
        timings={}
        start=perf_counter()
        ix=np.argsort(np.linalg.norm(self.refs[:,-2:]-z[0],axis=1),kind="stable")[:8]
        dist=np.abs(X[:,None,:-2]-self.refs[None,ix,:-2]).sum(-1).min(1)
        values["G1"]=np.exp(-dist)
        timings["G1"]=perf_counter()-start
        start=perf_counter()
        reg=self.ridge.predict(X)
        values["G2"]=np.mean((np.abs(reg[:,None,:]+self.residual[None,:,:]-y[:,None,:])<=np.array([.35,.50])).all(-1),1)
        timings["G2"]=perf_counter()-start
        for g,nets in self.ref_out.items():
            start=perf_counter()
            variant={v:k for k,v in PAIRS.items()}["MLP_"+g]
            vv=[inference(m(*x),torch.from_numpy(y),g,self.data.scale,self.data.r_prior)["J"].numpy() for m in nets]
            values[variant]=np.mean(vv,axis=0)
            timings[variant]=perf_counter()-start
        return values,timings


def beta_lock():
    q=list(csv.DictReader((R/"models/union/Predictions.csv").open()))
    dev=defaultdict(lambda:defaultdict(list))
    for r in q:
        if r["split"]=="Validation":
            dev[r["model"]][r["target_id"]].append((float(r["pred_J"]),int(r["J"])))
    names=dict(G2="V1_ridge",**PAIRS)
    choice={}
    trace=[]
    for g,label in names.items():
        opts=[]
        for b in (.5,1.,2.):
            scores=[]
            allowed=True
            for v in dev[label].values():
                ab=np.array(v)
                w=np.maximum(ab[:,0],1e-6)**b
                ess=w.sum()**2/(w@w)/len(w)
                allowed=bool(allowed and ess>=.5)
                scores.append(float(w@ab[:,1]/w.sum()))
            t=np.mean(scores)
            opts.append((t if allowed else -1,b))
            trace.append(dict(arm=g,beta=b,val_weighted_observed_J=t,ESS_guard=allowed))
        chosen=max(opts,key=lambda q:(q[0],-q[1]))
        # If all beta values conflict with ESS, use the documented weakest action.
        choice[g]=.5 if chosen[0]<0 else chosen[1]
    names.pop("G5")
    names["G6"]="MLP_V4"
    val=lambda a:np.mean([terms(np.array(v)[:,1],np.array(v)[:,0]).mean() for v in dev[names[a]].values()])
    strong=min(names,key=val)
    dump(D/"p208_beta_lock.json",dict(beta=choice,trace=trace,strong_alternative=strong,
                 chosen_from="P207 observed Validation records only",validation_ll={a:float(val(a)) for a in names}))
    return choice,strong


def prepare(engine,scorer,panel,out):
    selections=[]
    banks={}
    costs={}
    begin=perf_counter()
    with (out/"proposals.jsonl").open("x",buffering=1) as stream:
        for tar in panel:
            t=perf_counter()
            y=engine.properties(tar["e"],tar["b"])[0:1].repeat(N,1)
            bank=cd(engine,y,seed("P208 fixed pool",tar["id"]))
            assert all(v["comp_status"]=="VALID" for v in bank)
            atom=[v["canonical_atoms"] for v in bank]
            val,secs=scorer.compute(atom,[tar["e"],tar["b"]])
            random=np.random.default_rng(seed("P208 fixed selector tape",tar["id"]))
            gumbel=random.gumbel(size=N)
            val["G7"]=val["G5"][random.permutation(N)]
            val["G0"]=np.ones(N)
            val["G6"]=val["G5"]
            picked={}
            own={}
            for shape in METHODS:
                started=perf_counter()
                if shape=="G0":
                    I=np.arange(K)
                elif shape in ("G1","G6"):
                    I=np.argsort(-val[shape],kind="stable")[:K]
                else:
                    beta=scorer.betas["G5" if shape=="G7" else shape]
                    I=np.argsort(-(beta*np.log(np.maximum(val[shape],1e-6))+gumbel),kind="stable")[:K]
                picked[shape]=I.tolist()
                own[shape]=(perf_counter()-started)+secs.get("G5" if shape in ("G6","G7") else shape,0.)
                assert len(set(picked[shape]))==8
            for j,c in enumerate(bank):
                c.update(target_id=tar["id"],draw_index=j,policy="CD",proposal_id=f"{tar['id']}:{j}",
                         scores={g:float(val[g][j]) for g in METHODS})
            write_rows(stream,bank)
            banks[tar["id"]]=bank;costs[tar["id"]]=own
            selections.append(dict(target=tar["id"],selected=picked,value_cpu_s=own,
                composition_elapsed_s=sum(q["comp_shared_seconds"] for q in bank),
                whole_planning_wall_s=perf_counter()-t))
    dump(out/"selection_lock.json",selections)
    dump(out/"selection_identity.json",dict(sha=sha(out/"selection_lock.json"),proposal_sha=sha(out/"proposals.jsonl"),
        beta_sha=sha(D/"p208_beta_lock.json"),wall_s=perf_counter()-begin))
    return banks,selections


def execute(engine,panel,bank,choice,out):
    start=perf_counter()
    physical=0
    actual=0
    yid={q["id"]:q for q in panel}
    with (out/"raw.jsonl").open("x",buffering=1) as raw, (out/"shared_topology.jsonl").open("x",buffering=1) as graph:
        for i,p in enumerate(choice,1):
            tar=yid[p["target"]]
            atom=bank[p["target"]]
            ordered=sorted({j for u in p["selected"].values() for j in u})
            assert len(ordered)<=16
            actual+=len(ordered)
            # Stable, proposal-indexed RNG; masks for unallocated positions do no geometry.
            M={}
            for start_id in (0,8):
                packets=[]
                keys=list(range(start_id,start_id+8))
                for j in keys:
                    v=atom[j]
                    if j not in ordered:
                        v=dict(v,comp_status="NOT_ALLOCATED")
                    packets.append(v)
                rs=scoring_records(engine,tar,packets,"Shared",f"p208 shared {start_id}","TM")
                assert len(rs)==8
                physical+=rs[0]["forward_calls"]
                for j,r in zip(keys,rs,strict=True):
                    if j in ordered:
                        # Attribute only the actual common topology forward block.
                        r.update(source_bank_idx=j,proposal_id=atom[j]["proposal_id"],composition_packet_id=atom[j]["proposal_id"])
                        M[j]=r
                        write_rows(graph,[r])
            for g in METHODS:
                rg=f"{g}:{tar['id']}:base"
                rr=[]
                for z,j in enumerate(p["selected"][g]):
                    a=M[j]
                    gg=p["composition_elapsed_s"]/8
                    pp=p["value_cpu_s"][g]/8
                    v=a|dict(arm=g,row_id=f"{rg}:{z}",request=f"{rg}:{z}",target_id=rg,draw_index=z,
                        composition_share_s=gg,completion_s=a["generation_share_s"]+gg+pp,
                        value_choice_s=pp,physical_comp_forwards=atom[0]["comp_forward_calls"],
                        proposal_logprob=atom[j]["ordered_composition_logprob"])
                    rr.append(v)
                write_rows(raw,rr)
            if i%4==0:print("P208",i,perf_counter()-start,flush=True)
    dump(out/"generation_receipt.json",dict(requests=len(panel)*8*8,matched_candidates=actual,
         topology_batch_forwards=physical,output_sha=sha(out/"raw.jsonl"),proposals_sha=sha(out/"proposals.jsonl"),
         selection_sha=sha(out/"selection_lock.json"),wall_s=perf_counter()-start,shared_topology_file_sha=sha(out/"shared_topology.jsonl")))


if __name__=="__main__":
    dev=torch.device("cuda")
    fail_guard(dev)
    torch.set_num_threads(1)
    panel=json.loads((D/"p208_targets.json").read_text())
    assert sha(D/"p208_targets.json")==json.loads((D/"p208_target_receipt.json").read_text())["sha"]
    engine=Engine(dev)
    scorer=Scoring()
    out=D/"p208_guidance"
    out.mkdir()
    bank,choice=prepare(engine,scorer,panel,out)
    execute(engine,panel,bank,choice,out)
