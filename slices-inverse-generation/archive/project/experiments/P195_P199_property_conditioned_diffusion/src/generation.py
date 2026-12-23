"""Paired conditional generation. A has known atoms; B never reads reference atoms."""
import argparse
import json
from pathlib import Path
from time import perf_counter
import numpy as np
import torch
from conditional import R,D,PMD,fail_guard,load_model,generate
from data189 import dump,seed,sha,GAINS,PAIRS
from gain179 import as_words,C2,c2

K=8


class Engine:
    def __init__(self,device):
        self.device=device
        self.receipt=json.loads((D/"data_receipt.json").read_text())
        assert self.receipt["label_npz_sha"]==sha(D/"labels.npz")
        panels_receipt=json.loads((D/"generation_panels_receipt.json").read_text())
        assert panels_receipt["panels_sha"]==sha(D/"generation_panels.json")
        self.mean=np.array(self.receipt["mean"])
        self.scale=np.array(self.receipt["scale"])
        self.domain=json.loads((PMD/"domain.json").read_text())["elements"]
        self.idx={v:i+1 for i,v in enumerate(self.domain)}
        self.models={}
        self.identities={}
        self.device=device

    def load(self,model,step):
        key=model,step
        if key not in self.models:
            ck=D/"training"/model/f"step{step}.pt"
            if model=="AR":
                import ar
                self.models[key]=ar.load(ck,self.device)
            else:
                self.models[key]=load_model(ck,self.device)
            self.identities[key]=sha(ck)
        return self.models[key],self.identities[key]

    def fixed(self,symbols):
        assert 0<len(symbols)<=20
        a=torch.zeros((K,20),device=self.device,dtype=torch.long)
        a[:,:len(symbols)]=torch.tensor([self.idx[i] for i in symbols], device=self.device)
        return a

    def properties(self,e,b):
        return torch.as_tensor((np.array([e,b])-self.mean)/self.scale,device=self.device,
                               dtype=torch.float32)[None].repeat(K,1)

    @torch.inference_mode()
    def pool(self,target,query,arm,task,step,tag,trace=False,schedule=None):
        query_name=query["name"]
        key=f"{tag}:{task}:{target['id']}"
        rg_seed=seed("P197 request",key)
        start=perf_counter()
        props=self.properties(query["e"],query["b"])
        energies=None
        comp_calls=0
        comp_s=0.
        supplied=target["atoms"] if task=="A" else None
        comp_id=None
        if arm.startswith("AR"):
            import ar
            net,digest=self.load("AR",step)
            rec=ar.generate(net,props,supplied,arm=="AR_C2",key)
            elapsed=perf_counter()-start
        else:
            assert task=="A" or arm=="D3"
            net,digest=self.load("D0" if arm.startswith("D0") else "D1",step)
            if supplied is None:
                gen,comp_id=self.load("composition",6000)
                comp_start=perf_counter()
                a,comp_calls=gen.generate(props,torch.Generator(device=self.device).manual_seed(
                    seed("P199 composition",key)))
                comp_s=perf_counter()-comp_start
            else:
                a=self.fixed(supplied)
            drive=props
            if schedule is not None:
                base=self.properties(target["e"],target["b"])
                drive=torch.stack([props if j==schedule else base for j in range(3)])
            state,calls,curves=generate(net,a,drive,key,
                guidance=2. if arm=="D2" else 1.,steps=16,trace=trace,d0=arm.startswith("D0"))
            if trace:
                energies=curves
            actual=a.cpu().numpy()
            elapsed=perf_counter()-start
            rec=[]
            for graph,by_a in zip(state,actual,strict=True):
                words_a=[self.domain[int(i)-1] for i in by_a if i]
                es=[(*PAIRS[i],GAINS[j]) for i,j in np.argwhere(graph)]
                words=as_words((),words_a,es)
                text=" ".join(words)
                c2ok=bool(es) and c2(words)
                nat=bool(es) and C2.native(text)
                rec.append(dict(text=text,tokens=words,stop="GRAPH" if es else "EMPTY_GRAPH",
                               atom_labels=words_a,native=nat,c2=c2ok,forward_calls=calls,
                               edge_count=len(es),graph=es))
        end=perf_counter()
        elapsed=max(elapsed,0)
        rows=[]
        for j,g in enumerate(rec):
            if supplied is not None:
                assert supplied==g["atom_labels"]
            name=f"{task}:{arm}:{step}:{target['id']}:{query_name}:{j}" + (
                 f":phase{schedule}" if schedule is not None else "")
            accept=g["native"] and (g["c2"] or arm=="AR_C0")
            pool=f"{task}:{arm}:{step}:{target['id']}:{query_name}" + (
                f":phase{schedule}" if schedule is not None else "")
            rows.append(dict(row_id=name,request=name,target_id=pool,comp_group=target["id"],
                draw_index=j,task=task,arm=arm,step=step,axis=query_name,phase=schedule,
                support=query.get("support","observed"),known_atoms=supplied,atom_symbols=g["atom_labels"],
                condition=dict(formation_energy_per_atom=query["e"]),reference_gap=query["b"],
                target_system="UNKNOWN",composition=",".join(sorted(g["atom_labels"])),
                sampling_seed=rg_seed,policy="default",slices=g["text"] if accept else "",
                raw_slices=g["text"],terminal=g["stop"],status="ACCEPTED" if accept else "REJECTED",
                prompt=supplied or [],logical_tokens=len(g["tokens"]),tokens=g["tokens"],
                c2_pass=g["c2"],native_pass=g["native"],forward_calls=g["forward_calls"],
                graph_condition_batch=2*K if arm=="D2" else K,
                physical_comp_forwards=comp_calls,composition_checkpoint_sha=comp_id,
                composition_share_s=comp_s/K,completion_s=(end-start)/K,
                generation_share_s=elapsed/K,graph_excerpt=g.get("graph"),trajectory=energies,
                checkpoint_sha=digest,reconstruction_seed=seed("P199 aligned geometry",key,j)%2**31))
        return rows


def make(args):
    dev=torch.device(args.device)
    fail_guard(dev)
    eng=Engine(dev)
    panels=json.loads((D/"generation_panels.json").read_text())
    output=D/args.tag
    output.mkdir(exist_ok=False)
    ckpts={a:int(v) for a,v in (i.split(":") for i in args.checkpoints.split(","))}
    arm_names=args.arms.split(",")
    n=0
    start=perf_counter()
    with (output/"raw.jsonl").open("x",buffering=1) as f:
        for arm in arm_names:
            for step in (args.steps if args.stage=="selection" else
                         [ckpts["AR" if arm.startswith("AR") else "D0" if arm.startswith("D0") else "D1"]]):
                for j,p in enumerate(panels[args.stage][args.offset:args.offset+args.limit], args.offset):
                    for task in args.tasks:
                        if task=="B" and arm not in ("D3","AR_C0","AR_C2"):
                            continue
                        if task=="A" and arm=="D3":
                            continue
                        props=p.get("properties",[dict(name="base",e=p["e"],b=p["b"])])
                        props=props if args.axes else props[:1]
                        if args.stage=="selection" and not args.phase and (arm!="D1" or j>=6):
                            props=props[:1]
                        if args.stage=="selection":
                            props=[v for v in props if v["name"]!="joint"]
                        if args.only_changes:
                            props=[q for q in props if q["name"]!="base"]
                        for q in props:
                            for phase in ([None,0,1,2] if args.phase and q["name"] in ("E","B") else [None]):
                                rs=eng.pool(p,q,arm,task,step,args.stage,trace=False,schedule=phase)
                                for v in rs:
                                    f.write(json.dumps(v,allow_nan=False)+"\n")
                                n+=len(rs)
                    if (j+1)%4==0:
                        print(arm,step,j+1,n,perf_counter()-start,flush=True)
    dump(output/"generation_receipt.json",dict(requests=n,arm_names=arm_names,phase=args.stage,wall_s=perf_counter()-start,
          input_sha=sha(D/"generation_panels.json"),output_sha=sha(output/"raw.jsonl")))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("selection","fair","independent"))
    p.add_argument("tag")
    p.add_argument("--arms",default="D0,D1,D2,D3,AR_C0,AR_C2")
    p.add_argument("--device",default="cuda")
    p.add_argument("--tasks",default="AB")
    p.add_argument("--steps",type=int,nargs="+",default=[3000,6000,12000])
    p.add_argument("--checkpoints",default="D0:12000,D1:12000,AR:12000")
    p.add_argument("--limit",type=int,default=100)
    p.add_argument("--offset",type=int,default=0)
    p.add_argument("--only-changes",action="store_true")
    p.add_argument("--axes",action="store_true")
    p.add_argument("--phase",action="store_true")
    make(p.parse_args())
