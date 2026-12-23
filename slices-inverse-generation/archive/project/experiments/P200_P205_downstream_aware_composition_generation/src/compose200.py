"""Frozen proposal and topology adapters on a shared ordered composition contract."""
from collections import Counter
from dataclasses import asdict, dataclass
from functools import lru_cache
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import torch

import ar
from conditional import fail_guard, generate as diffuse
from data189 import GAINS, PAIRS, dump, seed, sha
from gain179 import C2, TOKENS, as_words, c2
from generation import Engine
from mask30 import Masks, Prefix
from prepare200 import D, OLD, R

K=8
SITES=20
INDEX_TOKENS={ar.rng_vocab[str(i)] for i in range(SITES)}
BOS=ar.BOS
EOS=ar.EOS


@lru_cache(maxsize=None)
def chemistry_order(symbol):
    from pymatgen.core import Element
    element=Element(symbol)
    return (float(element.X), element.Z) if np.isfinite(element.X) else (float("inf"),element.Z)


@dataclass(frozen=True)
class Composition:
    """Absolute multiplicities, represented in a deterministic chemical order."""
    counts: tuple
    atoms: tuple

    @classmethod
    def validate(cls,atoms,universe):
        if not 1<=len(atoms)<=SITES or any(a not in universe for a in atoms):
            raise ValueError("COMPOSITION_OUT_OF_SHARED_DOMAIN")
        counts=Counter(atoms)
        key=tuple(sorted(counts.items(),key=lambda kv:chemistry_order(kv[0])))
        return cls(key,tuple(a for a,n in key for _ in range(n)))


def packet(atoms,engine,terminal,tape,trace):
    try:
        c=Composition.validate(atoms,engine.idx)
        status="VALID" if terminal in ("EDGE_START","EOS","ATOM_CAP") else "PREFIX_FAILED"
    except ValueError:
        c=None;status="COMPOSITION_OUT_OF_SHARED_DOMAIN"
    p=[r["p"] for r in trace]
    return dict(comp_status=status,native_atoms=atoms,canonical_atoms=c.atoms if c else (),
                counts=c.counts if c else (),atom_count=len(atoms),terminal=terminal,
                composition_seed=tape,ordered_path_logprob=float(sum(np.log(x) for x in p)) if p else None,
                proposals=trace)


def steps_of_comp(z,chosen):
    # The probability vector is recorded in the frozen model's original token-ID basis.
    tok=int(chosen)
    probabilities=z.detach().cpu().tolist()
    p=probabilities[tok]
    if not(0<p<=1) or not np.isfinite(probabilities).all():
        raise ValueError("Nonfinite or zero realized proposal probability")
    return dict(token_id=tok,p=p,distribution=probabilities)


@torch.inference_mode()
def cd(engine,y,tape):
    net,h=engine.load("composition",6000)
    dev=y.device
    g=torch.Generator(device=dev).manual_seed(tape)
    state=None
    inp=torch.full((len(y),1),net.bos,device=dev,dtype=torch.long)
    alive=[True]*len(y); atoms=[[] for _ in y]; history=[[] for _ in y]
    end=["ATOM_CAP"]*len(y)
    start=perf_counter()
    calls=0
    for i in range(SITES):
        out,state=net(inp,y,state)
        z=out[:,0,:]
        if i==0:
            z[:,0]=-torch.inf
        prob=z.softmax(-1)
        u=torch.rand((len(y),1),device=dev,generator=g)
        inp=(prob.cumsum(-1)<u).sum(-1,keepdim=True).clamp_max(net.elements)
        for j,token in enumerate(inp[:,0].tolist()):
            if not alive[j]:
                continue
            history[j].append(steps_of_comp(prob[j],token))
            if token==0:
                end[j]="EOS"
                alive[j]=False
            else:
                atoms[j].append(engine.domain[token-1])
        calls+=1
        if not any(alive):
            break
    dt=perf_counter()-start
    return [packet(v,engine,w,tape,t)|dict(comp_hash=h,comp_forward_calls=calls,comp_shared_seconds=dt/len(y),
                 ordered_composition_logprob=float(sum(np.log(q["p"]) for q in t)))
            for v,w,t in zip(atoms,end,history,strict=True)]


@torch.inference_mode()
def cm(engine,y,tape):
    model,h=engine.load("AR",3000)
    dev=y.device
    s=[Prefix(C2) for _ in y]
    mask_set=Masks(C2)
    rng=torch.Generator(device=dev).manual_seed(tape)
    x=torch.full((len(y),1),BOS,device=dev,dtype=torch.long)
    alive=[True]*len(y); atoms=[[] for _ in y]; history=[[] for _ in y]
    end=["LENGTH"]*len(y)
    sym=torch.zeros((len(y),7),device=dev)
    first=[None]*len(y)
    start=perf_counter()
    calls=0
    for j in range(ar.CONFIG["block_size"]):
        z=model(x,prop=y,sym=sym)[0][:,-1,:].clone()
        mask=torch.ones_like(z,dtype=torch.bool)
        lines,cols=[],[]
        for i,state in enumerate(s):
            allowed=mask_set.allowed_ids(state,ar.CONFIG["block_size"]-j) if alive[i] else (EOS,)
            if not allowed:
                end[i]="DEAD_PREFIX";alive[i]=False
                allowed=(EOS,)
            lines.extend([i]*len(allowed));cols.extend(allowed)
        mask[lines,cols]=False
        p=z.masked_fill_(mask,-torch.inf).softmax(-1)
        u=torch.rand((len(y),1),device=dev,generator=rng)
        tok=(p.cumsum(-1)<u).sum(-1).clamp_max(p.shape[1]-1)
        for i,w in enumerate(tok.tolist()):
            if not alive[i]:
                continue
            history[i].append(steps_of_comp(p[i],w))
            if w not in ar.ATOM_IDS:
                first[i]=w
                # Empty-header prefix is the previously trained interface.
                # A foreign header would make this proposal non-exchangeable.
                end[i]="EDGE_START" if w in INDEX_TOKENS else "HEADER_OR_EOS"
                alive[i]=False
            else:
                word=TOKENS[w]
                s[i].append(word)
                atoms[i].append(word)
        calls+=1
        if not any(alive):
            break
        x=torch.cat((x,tok[:,None]),1)
    dt=perf_counter()-start
    return [packet(v,engine,w,tape,t)|dict(comp_hash=h,comp_forward_calls=calls,comp_shared_seconds=dt/len(y),
                 discarded_first_edge_token=f,ordered_composition_logprob=(
                     float(sum(np.log(q["p"]) for q in t[:-1])+np.log(sum(t[-1]["distribution"][j] for j in INDEX_TOKENS)))
                     if w=="EDGE_START" else None))
            for v,w,t,f in zip(atoms,end,history,first,strict=True)]


def classify(words,terminal):
    text=" ".join(words)
    if not words or terminal not in {"EOS","GRAPH"}:
        return dict(text=text,slices="",c2=False,native=False,terminal=terminal)
    c2_ok=c2(words)
    native=C2.native(text)
    return dict(text=text,slices=text if c2_ok and native else "",c2=c2_ok,native=native,terminal=terminal)


@torch.inference_mode()
def td(engine,atoms,y,same_key):
    net,h=engine.load("D1",12000)
    a=torch.zeros((len(y),SITES),device=y.device,dtype=torch.long)
    for j,aa in enumerate(atoms):
        if aa:
            a[j,:len(aa)]=torch.tensor([engine.idx[w] for w in aa],device=y.device)
    if not a.any():
        return [classify([],"COMPOSITION_FAIL") for _ in atoms],0,h
    graph,forwards,_=diffuse(net,a,y,same_key,steps=16)
    out=[]
    for comp,bits in zip(atoms,graph,strict=True):
        if not comp:
            out.append(classify([],"COMPOSITION_FAIL"))
            continue
        edges=[(*PAIRS[i],GAINS[j]) for i,j in np.argwhere(bits)]
        ws=as_words((),comp,edges)
        out.append(classify(ws,"GRAPH" if edges else "EMPTY_GRAPH")|dict(graph=edges))
    return out,forwards,h


@torch.inference_mode()
def tm(engine,atoms,y,tape):
    """Variable-length atom prompts. Use the unmodified C2 state machine per row."""
    model,h=engine.load("AR",3000)
    dev=y.device
    maxlen=ar.CONFIG["block_size"]
    x=torch.full((len(y),maxlen+1),EOS,device=dev,dtype=torch.long)
    x[:,0]=BOS
    length=[len(a)+1 for a in atoms]
    states=[Prefix(C2) for _ in y]
    traces=[list(a) for a in atoms]
    for j,aa in enumerate(atoms):
        if aa:
            x[j,1:length[j]]=torch.tensor([ar.rng_vocab[w] for w in aa],device=dev)
        for w in aa:
            states[j].append(w)
    finished=[not a for a in atoms]
    terminal=["COMPOSITION_FAIL" if not a else "LENGTH" for a in atoms]
    mask_set=Masks(C2)
    sym=torch.zeros((len(y),7),device=dev)
    g=torch.Generator(device=dev).manual_seed(tape)
    forwards=0
    device_rows=torch.arange(len(y),device=dev)
    for _ in range(maxlen):
        if all(finished):
            break
        z=model(x[:,:max(length)],prop=y,sym=sym)[0][device_rows,torch.tensor(length,device=dev)-1]
        mask=torch.ones_like(z,dtype=torch.bool)
        lines,cols=[],[]
        for i,s in enumerate(states):
            if not finished[i] and length[i]-1>=maxlen:
                finished[i]=True
            allowed=(EOS,) if finished[i] else tuple(t for t in mask_set.allowed_ids(s,maxlen-(length[i]-1)) if t not in ar.ATOM_IDS)
            if not allowed:
                terminal[i]="DEAD_PREFIX";finished[i]=True
                allowed=(EOS,)
            lines.extend([i]*len(allowed));cols.extend(allowed)
        mask[lines,cols]=False
        p=z.masked_fill_(mask,-torch.inf).softmax(-1)
        u=torch.rand((len(y),1),device=dev,generator=g)
        tok=(p.cumsum(-1)<u).sum(-1).clamp_max(p.shape[1]-1)
        forwards+=1
        for i,w in enumerate(tok.tolist()):
            if finished[i]:
                continue
            if w==EOS:
                states[i].append("<")
                assert states[i].phase=="ended"
                finished[i]=True;terminal[i]="EOS"
                continue
            if length[i]>=maxlen:
                finished[i]=True
                continue
            x[i,length[i]]=w
            length[i]+=1
            word=TOKENS[w]
            traces[i].append(word)
            states[i].append(word)
    results=[classify(w,z) for w,z in zip(traces,terminal,strict=True)]
    return results,forwards,h


def scoring_records(engine,target,packets,arm,policy_key,topology,query_key="base",case=None):
    y=engine.properties(target["e"],target["b"])
    atoms=[list(v["canonical_atoms"]) if v["comp_status"]=="VALID" else [] for v in packets]
    t=perf_counter()
    diff_key=f"P200:{policy_key}:{target['id']}"
    ar_tape=seed("P200 T_M common tape",diff_key)
    if topology=="TM":
        out,calls,h=tm(engine,atoms,y,ar_tape)
    else:
        out,calls,h=td(engine,atoms,y,diff_key)
    elapsed=perf_counter()-t
    group=f"{arm}:{target['id']}:{query_key}"
    records=[]
    for j,(p,a,v) in enumerate(zip(packets,atoms,out,strict=True)):
        row_id=f"{group}:{j}"
        records.append(dict(row_id=row_id,request=row_id,target_id=group,comp_group=target["id"],task="B",
          draw_index=j,arm=arm,axis=query_key,step=3000 if topology=="TM" else 12000,phase=None,case=case,
          support=target["support"]["category"],known_atoms=None,atom_symbols=a,composition=",".join(sorted(a)),
          comp_status=p["comp_status"],composition_packet_id=f"{target['id']}:{p['policy']}:{j}",
          condition=dict(formation_energy_per_atom=target["e"]),reference_gap=target["b"],target_system="UNKNOWN",
          sampling_seed=seed("P200 pool",policy_key,target["id"]),policy="default",slices=v["slices"],
          raw_slices=v["text"],terminal=v["terminal"],status="ACCEPTED" if v["slices"] else "REJECTED",
          prompt=[],tokens=v["text"].split(),logical_tokens=len(v["text"].split()),
          c2_pass=v["c2"],native_pass=v["native"],forward_calls=calls,
          physical_comp_forwards=p["comp_forward_calls"],graph_condition_batch=K,
          composition_checkpoint_sha=p["comp_hash"],composition_share_s=p["comp_shared_seconds"],
          completion_s=elapsed/K+p["comp_shared_seconds"],generation_share_s=elapsed/K,
          checkpoint_sha=h,reconstruction_seed=seed("P200 reconstruction",policy_key,target["id"],j)%2**31))
    return records


def write_rows(f,rows):
    for r in rows:
        f.write(json.dumps(r,allow_nan=False,separators=(",",":"))+"\n")


def native(engine,target,stage):
    q=dict(name="base",e=target["e"],b=target["b"])
    runs=[]
    for a,k in (("AR_C2",3000),("D3",12000)):
        v=engine.pool(target,q,a,"B",k,stage)
        runs.extend(v)
    return runs


def historical(engine,targets):
    files=(OLD/"data/p197_ar/raw.jsonl",OLD/"data/p197_diff/raw.jsonl")
    orig={}
    for f in files:
        for line in f.open():
            q=json.loads(line)
            if q["task"]=="B" and q["arm"] in ("AR_C2","D3"):
                orig[q["row_id"]]=q
    replay_table=[]
    raw_path=D/"p200_historical_replay.jsonl"
    with raw_path.open("x",buffering=1) as stream:
        for t in targets:
            now=native(engine,t,"fair")
            for q in now:
                old=orig[q["row_id"]]
                keys=("tokens","native_pass","c2_pass","atom_symbols","slices","status","sampling_seed","checkpoint_sha")
                mismatched=[k for k in keys if q[k]!=old[k]]
                replay_table.append(dict(request=q["row_id"],mismatches=mismatched))
            write_rows(stream,now)
    bad=[q for q in replay_table if q["mismatches"]]
    dump(D/"historical_replay_receipt.json",dict(rows=len(replay_table),failures=bad,
                      old_reconstruction_reused_if_exact=True,output_sha=sha(raw_path)))
    if bad:
        raise RuntimeError(f"P197 historical reproduction has {len(bad)} nonidentical requests")
    print("P197 NATIVE REPLAY EXACT",len(replay_table),flush=True)


def augment(stream,bank,target,policy):
    for j,p in enumerate(bank):
        p.update(policy=policy,target_id=target["id"],draw_index=j)
    write_rows(stream,bank)
    return bank


def run_factorial(engine,panel):
    out=D/"p200_factorial"
    out.mkdir()
    begin=perf_counter()
    with (out/"raw.jsonl").open("x",buffering=1) as f, (out/"proposals.jsonl").open("x",buffering=1) as prop:
        for i,t in enumerate(panel,1):
            key=f"p200_independent:B:{t['id']}"
            native_rows=native(engine,t,"p200_independent")
            conditions=engine.properties(t["e"],t["b"])
            source={"CM":cm(engine,conditions,seed("P197 AR pairing",key)),
                    "CD":cd(engine,conditions,seed("P199 composition",key))}
            for tag,bank in source.items():
                augment(prop,bank,t,tag)
                a="AR_C2" if tag=="CM" else "D3"
                v=[x for x in native_rows if x["arm"]==a]
                for p,x in zip(bank,v,strict=True):
                    same=(p["native_atoms"]==x["atom_symbols"])
                    if not same and p["terminal"]!="HEADER_OR_EOS":
                        raise ValueError((t["id"],tag,p["native_atoms"],x["atom_symbols"]))
                    x.update(arm="N0" if tag=="CM" else "N1",case="native",
                             support=t["support"]["category"],comp_status=p["comp_status"],
                             composition_packet_id=f"{t['id']}:{tag}:{p['draw_index']}")
                    if tag=="CM":
                        x["composition_share_s"]=p["comp_shared_seconds"]
                    x["target_id"]=f"{x['arm']}:{t['id']}:base"
            write_rows(f,native_rows)
            for name,composition,topology in (("X00","CM","TM"),("X01","CM","TD"),("X10","CD","TM"),("X11","CD","TD")):
                write_rows(f,scoring_records(engine,t,source[composition],name,"factorial",topology,case="factorial"))
            if i%4==0:
                print("FACTORIAL",i,len(panel),perf_counter()-begin,flush=True)
    dump(out/"generation_receipt.json",dict(requests=len(panel)*6*K,wall_s=perf_counter()-begin,
              output_sha=sha(out/"raw.jsonl"),proposals_sha=sha(out/"proposals.jsonl")))


def run_response(engine,panel):
    out=D/"p201_response"
    out.mkdir()
    begin=perf_counter()
    with (out/"raw.jsonl").open("x",buffering=1) as f, (out/"proposals.jsonl").open("x",buffering=1) as g:
        for i,t in enumerate(panel,1):
            controls=t["interventions"]
            for name in (*controls,"no_target"):
                tape=seed("P201 composition paired",t["id"],"alt" if name=="rng_only" else "base")
                if name=="no_target":
                    x=torch.stack([engine.properties(*q)[0] for q in t["no_target_mixture"]])
                    source_properties=t["no_target_mixture"]
                else:
                    key=controls[name]["y"]
                    x=engine.properties(*key)
                    source_properties=[key]*K
                bank=cd(engine,x,tape)
                for p,y in zip(bank,source_properties,strict=True):
                    p["composition_target"]=y
                    p["reporting_target"]=[t["e"],t["b"]]
                    p["intervention_support"]=controls[name]["support"]["category"] if name in controls else "marginal"
                augment(g,bank,t,name)
                write_rows(f,scoring_records(engine,t,bank,name,"p201 common controls","TD",name,t["cohort"]))
            if i%4==0:
                print("RESPONSE",i,len(panel),perf_counter()-begin,flush=True)
    dump(out/"generation_receipt.json",dict(requests=len(panel)*8*K,wall_s=perf_counter()-begin,
                  output_sha=sha(out/"raw.jsonl"),proposals_sha=sha(out/"proposals.jsonl")))


def smoke(engine):
    y=engine.properties(-1.1,.65)
    t=dict(id="SYNTHETIC",e=-1.1,b=.65,support=dict(category="mock"))
    a=Composition.validate(["O","Na","O"],engine.idx)
    assert a==Composition.validate(["O","O","Na"],engine.idx)
    assert len(a.atoms)==3 and a.atoms==("Na","O","O") and sum(q[1] for q in a.counts)==3
    for generator,style in ((cm,"CM"),(cd,"CD")):
        x=generator(engine,y,139)
        for j,p in enumerate(x):
            p.update(policy=style,draw_index=j)
            assert p["proposals"] and all(abs(sum(v["distribution"])-1)<1e-5 for v in p["proposals"])
        for top in ("TM","TD"):
            rs=scoring_records(engine,t,x,"CPU_SMOKE","mock",top)
            assert len(rs)==K
            for p,r in zip(x,rs,strict=True):
                assert list(p["canonical_atoms"])==r["atom_symbols"] or p["comp_status"]!="VALID"
                assert r["known_atoms"] is None
    print("PASS chemical order, native vocabulary, complete probabilities, identical topology prompts and hidden-condition exclusion")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=("factorial","response","smoke"))
    args=parser.parse_args()
    dev=torch.device("cpu" if args.phase=="smoke" else "cuda")
    fail_guard(dev)
    e=Engine(dev)
    if args.phase=="smoke":
        smoke(e)
    else:
        v=json.loads((D/"targets_receipt.json").read_text())
        assert sha(D/"targets.json")==v["sha"]
        panels=json.loads((D/"targets.json").read_text())
        if args.phase=="factorial":
            historical(e,panels["historical_replay"])
            run_factorial(e,panels["factorial"])
        else:
            run_response(e,panels["response"])
