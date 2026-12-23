"""Composition holdout, causal state training, and paired CPU generation."""
from collections import Counter
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

import ar
from assets import assert_inputs, sha
from data189 import read_rows
from gain179 import C2, TOKENS, as_words, c2
from mask30 import Masks, Prefix

ROOT = Path(__file__).resolve().parents[1]
E = ROOT.parent
AUDIT = ROOT / "P225_shared_audit"
DATA = ROOT / "data"
P195 = E / "P195_P199_property_conditioned_diffusion"
CP = P195 / "data/training/AR/step3000.pt"
LABELS = P195 / "data/labels.npz"
CORPUS = E / "P174_P179_periodic_gain_graph_diffusion/data/Certified_Gain_Graphs.jsonl.gz"
WINDOW = 415
STEPS = 128
SPLITS = ("Train", "Validation", "Discovery", "Independent")
PHASES = ("header", "atoms", "edge", "second", "image", "ended")
ARMS = ("B0", "B1", "B3", "B4", "I12", "I13")
SEED = 22501

def key(*xs):
    return hashlib.sha256(json.dumps(xs, sort_keys=True).encode()).hexdigest()

def dump(path, data):
    with path.open("x") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")

def load(path):
    return json.loads(path.read_text())

def write_csv(path, rows):
    with path.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def composition(atoms):
    from math import gcd
    from functools import reduce
    counts = Counter(atoms)
    div = reduce(gcd, counts.values())
    return tuple(sorted((a, n//div) for a,n in counts.items()))

def prepare():
    started = perf_counter()
    rows = list(read_rows())
    labels = np.load(LABELS)
    y = labels["y"]
    assert len(y) == len(rows)
    assert y.shape[1] == 2 and np.isfinite(y).all()
    locks = assert_inputs()
    locks[str(CORPUS)] = sha(CORPUS)
    prior = [
        E/"P180_P184_gauge_feasible_discrete_diffusion/P184_independent_generation/P184_Discovery_Targets.csv",
        E/"P185_P189_periodic_multiedge_diffusion/data/panel_manifest.csv",
        E/"P190_P194_node_coverage_constrained_diffusion/data/P190_All_Request_Join.csv",
        P195/"data/generation_panels.json",
        E/"P200_P205_downstream_aware_composition_generation/data/targets.json",
        E/"P206_P210_downstream_distribution_guidance/data/p208_targets.json",
        E/"P216_P220_ar_fixed_k2/manifests/targets.json",
    ]
    keys = [composition(r["atoms"]) for r in rows]
    ids = {r["id"]: i for i,r in enumerate(rows)}
    name_keys = {}
    for r,k in zip(rows,keys,strict=True):
        name_keys.setdefault(r["composition"], set()).add(k)
    used_comp, used_y = set(), set()
    for p in prior:
        locks[str(p)] = sha(p)
        if p.suffix == ".csv":
            with p.open() as f:
                for r in csv.DictReader(f):
                    used_comp.update(name_keys.get(r.get("composition"), set()))
        else:
            q = load(p)
            for r in (q if isinstance(q,list) else [a for x in q.values() for a in x]):
                if r.get("id") in ids:
                    used_comp.add(keys[ids[r["id"]]])
                if "e" in r and "b" in r:
                    used_y.add(tuple(np.round([r["e"], r["b"]],9)))
    used_y.update(tuple(np.round(y[i],9)) for i,k in enumerate(keys) if k in used_comp)
    sets = {s: [int(i) for i in labels[s]] for s in ("Train","Validation")}
    by_comp = {s: set(keys[i] for i in ii) for s,ii in sets.items()}
    assert not by_comp["Train"] & by_comp["Validation"]
    lo,hi = np.quantile(y[sets["Train"]], [.01,.99], axis=0)
    panels = {s:[] for s in ("Discovery","Independent")}
    sets |= {s: [] for s in panels}
    assigned_target = {}
    rejection = Counter()
    for i in sorted((int(i) for i in labels["Calibration"]), key=lambda i:key("P225 row",rows[i]["id"])):
        k, target = keys[i], tuple(np.round(y[i],9))
        if k in used_comp or k in by_comp["Train"] or k in by_comp["Validation"] or target in used_y:
            rejection["prior-or-train-validation-composition-or-prior-target"] += 1
            continue
        name = "Discovery" if int(key("P225 split",k)[0],16) < 8 else "Independent"
        if assigned_target.get(target,name) != name:
            rejection["cross-holdout-exact-target"] += 1
            continue
        assigned_target[target] = name
        sets[name].append(i)
    for a, aa in sets.items():
        for b,bb in sets.items():
            if a != b:
                assert not set(keys[i] for i in aa) & set(keys[j] for j in bb)
    train_y = y[labels["Train"]]
    for name in panels:
        seen = set()
        quota = {False:6, True:6}
        for i in sets[name]:
            target = y[i]
            support = int(((abs(train_y[:,0]-target[0])<=.35) & (abs(train_y[:,1]-target[1])<=.50)).sum())
            gap = bool(target[1] > .2)
            if keys[i] in seen or quota[gap] == 0 or support < 8 or not ((target >= lo) & (target <= hi)).all():
                continue
            quota[gap]-=1
            seen.add(keys[i])
            panels[name].append(dict(i=i,id=rows[i]["id"],reference_composition=rows[i]["composition"],
                e=float(target[0]),b=float(target[1]),support=support,
                cond=((target-labels["loc"])/labels["scale"]).tolist()))
        assert len(panels[name])==12
    locks[str(AUDIT/"prereg.md")] = sha(AUDIT/"prereg.md")
    dump(AUDIT/"input_locks.json", locks)
    dump(AUDIT/"frozen_eval_lock.json", load(E/"P216_P220_ar_fixed_k2/manifests/frozen_eval_lock.json"))
    for s in SPLITS:
        write_csv(AUDIT/f"{s}_manifest.csv", [
            dict(index=i, material_id=rows[i]["id"], composition=rows[i]["composition"],
                 reduced_composition_identity=key(keys[i]), cif_sha256=rows[i].get("CIF_sha",""),
                 tuple_sha256=rows[i].get("tuple_sha",""),
                 formation_energy=y[i,0], bandgap=y[i,1],
                 source="P195 labels.npz mapped to certified corpus row") for i in sets[s]])
    for n,panel in panels.items():
        dump(AUDIT/f"{n}_panel.json",panel)
    dump(AUDIT/"data_receipt.json",dict(seconds=perf_counter()-started,rows=len(rows),
        counts={s:len(sets[s]) for s in SPLITS},compositions={s:len(set(keys[i] for i in sets[s])) for s in SPLITS},
        excluded_prior_compositions=len(used_comp), excluded_prior_targets=len(used_y),
        rejection=dict(rejection), panel_alignment={s: len(panel) for s,panel in panels.items()},
        initial_condition_exposure="P195 Train; Validation used for prior monitoring",
        independent_panel_inference="NOT_RUN",sealed_P146="NOT_ACCESSED"))

def check_locks():
    for p,h in load(AUDIT/"input_locks.json").items():
        if sha(Path(p)) != h:
            raise RuntimeError(f"Frozen input mismatch {p}")

def features(state, position):
    p = [float(state.phase == q) for q in PHASES]
    n = state.n
    if n is None:
        n=0
    missing = max(0, n-state.coverage_bits.bit_count())
    u = state.u if state.phase in ("second", "image") else None
    v = state.v if state.phase=="image" else None
    return [*p,n/20.,missing/20.,(WINDOW-position)/WINDOW,
            (u+1)/20. if u is not None else 0.,(v+1)/20. if v is not None else 0.,position/WINDOW]

def placebo(position):
    p = position/WINDOW
    return [p**(1 + n%4) if n < 8 else (1-p)**(n-7) for n in range(12)]

def replay(tokens, masks):
    state = Prefix(C2)
    values, allowed, violations = [], [], []
    for j,w in enumerate(tokens):
        values.append(features(state,j))
        support = masks.allowed_ids(state, WINDOW-j)
        allowed.append(support)
        if w not in support:
            violations.append((j,w,state.phase,state.n))
        if w != ar.EOS:
            state.append(TOKENS[w])
    return values,allowed,violations

def plan(lengths, pool, seed=SEED, steps=STEPS):
    rng=np.random.default_rng(seed)
    buckets=[pool[(lengths[pool]>=a)&(lengths[pool]<a+24)] for a in range(0,432,24)]
    p=np.array([len(b) for b in buckets])/len(pool)
    out=[]
    for _ in range(steps):
        b=buckets[int(rng.choice(len(buckets),p=p))]
        out.append(rng.choice(b,8,replace=len(b)<8).tolist())
    return out

class Predictor(nn.Module):
    """Unchanged v4 model plus optional zero-output residual on main logits."""
    def __init__(self, arm, base):
        super().__init__()
        self.arm = arm
        self.base = base
        self.extra = nn.Sequential(nn.Linear(12,24),nn.Tanh(),nn.Linear(24,len(TOKENS))) if arm in ("I12","B4") else None
        if self.extra is not None:
            nn.init.zeros_(self.extra[-1].weight)
            nn.init.zeros_(self.extra[-1].bias)

    def forward(self, x, prop, external=None):
        z = self.base(x,prop=prop,sym=prop.new_zeros((len(x),7)))[0]
        if self.extra is None:
            return z
        if external is None:
            raise ValueError("Causal features must be declared explicitly")
        correction = self.extra(external)
        if correction.ndim == 2:
            return z[:,-1] + correction
        return z+correction

def tensors(ii, tokens,lengths,prop):
    n = int(max(lengths[ii]))
    x=torch.from_numpy(tokens[ii,:n-1].copy())
    x=F.pad(x,(1,0),value=ar.BOS)
    labels=torch.from_numpy(tokens[ii,:n].copy())
    labels.masked_fill_(torch.arange(n)[None,:]>=torch.tensor(lengths[ii,None]),-100)
    return x, labels, prop[ii]

def supplementary(ii, cache, n, arm, labels):
    if arm == "B4":
        return torch.tensor([placebo(j) for j in range(n)])[None,:,:].expand(len(ii),-1,-1),None
    if arm == "I12":
        return torch.tensor([cache[i][0]+[[0.]*12]*(n-len(cache[i][0])) for i in ii]),None
    if arm == "I13":
        dest = torch.zeros((*labels.shape,len(TOKENS)),dtype=torch.bool)
        dest[:,:,ar.EOS]=labels==-100
        rr,tt,ss=[],[],[]
        for batch,i in enumerate(ii):
            for j,support in enumerate(cache[i][1]):
                rr.extend([batch]*len(support))
                tt.extend([j]*len(support))
                ss.extend(support)
        dest[rr,tt,ss]=True
        return None,dest
    return None,None

def train():
    started = perf_counter()
    check_locks()
    torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS","1")))
    torch.manual_seed(SEED)
    tokens,lengths=ar.token_data()
    label=np.load(LABELS)
    prop=torch.tensor((label["y"]-label["loc"])/label["scale"],dtype=torch.float32)
    schedule=plan(lengths,label["Train"])
    val=sorted(label["Validation"].tolist(),key=lambda i:key("P225 validation",i))[:96]
    used=sorted(set(val)|{i for batch in schedule for i in batch})
    cache={}
    mask=Masks(C2)
    violations=[]
    for i in used:
        f,a,v=replay(tokens[i,:lengths[i]].tolist(),mask)
        cache[i]=(f,a)
        violations.extend(dict(i=i,position=j,token=TOKENS[t],phase=p,n=n) for j,t,p,n in v)
    base=ar.load(CP,"cpu")
    for i in used[:20]:
        seq=tokens[i,:lengths[i]].tolist()
        for j in (0,len(seq)//2,len(seq)-1):
            partial=replay(seq[:j+1],Masks(C2))
            assert partial[0][-1]==cache[i][0][j]
        assert len(cache[i][0])==len(seq)
    pre=Predictor("I12",base)
    x,y,p=tensors(used[:3],tokens,lengths,prop)
    external,_=supplementary(used[:3],cache,x.shape[1],"I12",y)
    assert torch.equal(pre(x,p,external),base(x,prop=p,sym=p.new_zeros((len(x),7)))[0])
    dummy=torch.diag(torch.arange(4,dtype=torch.float64)+1.)
    oracle_z=torch.log(dummy.diagonal())
    valid=oracle_z[:3]
    legal=-valid[1]+torch.logsumexp(valid,0)
    log_mass=torch.logsumexp(valid,0)-torch.logsumexp(oracle_z,0)
    full=-oracle_z[1]+torch.logsumexp(oracle_z,0)
    assert torch.allclose(full,legal-log_mass,atol=1e-12)
    dump(AUDIT/"training_schedule.json",dict(seed=SEED,updates=schedule,val=val,tokens=sum(int(lengths[ii].sum()) for ii in schedule)))
    dump(AUDIT/"c2_model_gate.json",dict(real_rows=len(used),tokens=sum(int(lengths[i]) for i in used),
        violations=violations,zero_adapter_bitwise=True, prefix_only=True, algebra_error=float(abs(full-legal+log_mass)),
        seconds=perf_counter()-started))
    dest=DATA/"training"
    dest.mkdir()
    evaluated={}
    for arm in ("B3","B4","I12","I13"):
        if arm=="I13" and violations:
            print("ADMISSION FAIL for I13", len(violations),flush=True)
            continue
        begin=perf_counter()
        torch.manual_seed(SEED)
        model=Predictor(arm,ar.load(CP,"cpu"))
        optimizer=torch.optim.AdamW(model.parameters(),lr=2e-4)
        learning=[]
        model.train()
        for step,ii in enumerate(schedule,1):
            x,y,p=tensors(ii,tokens,lengths,prop)
            extra,legal_mask=supplementary(ii,cache,x.shape[1],arm,y)
            z=model(x,p,extra)
            if legal_mask is not None:
                z=z.masked_fill(~legal_mask,-torch.inf)
            loss=F.cross_entropy(z.transpose(1,2),y)
            assert torch.isfinite(loss)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
            assert torch.isfinite(norm)
            optimizer.step()
            learning.append(dict(step=step,loss=float(loss.detach()),gradient_norm=float(norm),tokens=int(lengths[ii].sum())))
        model.eval()
        stats=[]
        with torch.inference_mode():
            for ii in np.array_split(np.array(val),12):
                ii=ii.tolist()
                x,y,p=tensors(ii,tokens,lengths,prop)
                extra,_=supplementary(ii,cache,x.shape[1],arm,y)
                z=model(x,p,extra)[y!=-100].double()
                target=y[y!=-100]
                if not violations:
                    _,allowed=supplementary(ii,cache,x.shape[1],"I13",y)
                    zl=z.masked_fill(~allowed[y!=-100],-torch.inf)
                    lc=F.cross_entropy(zl,target,reduction="none")
                    l=F.cross_entropy(z,target,reduction="none")
                    logmass=zl.logsumexp(-1)-z.logsumexp(-1)
                    assert float((l-lc+logmass).abs().max())<1e-5
                    stats.append([len(l),float(l.sum()),float(lc.sum()),float(logmass.exp().sum()),
                         int((z.argmax(-1)==target).sum()),int((zl.argmax(-1)==target).sum())])
                else:
                    stats.append([len(z),float(F.cross_entropy(z,target,reduction="sum")),0.,0.,
                                  int((z.argmax(-1)==target).sum()),0])
        p=dest/f"{arm}.pt"
        torch.save(model.state_dict(),p)
        write_csv(dest/f"{arm}_learning.csv",learning)
        n,full,legal,mass,correct,cle=map(float,np.sum(stats,axis=0))
        res=dict(arm=arm,training_seconds=perf_counter()-begin,steps=STEPS,
             training_tokens=sum(a["tokens"] for a in learning),params=sum(q.numel() for q in model.parameters()),
             checkpoint_sha=sha(p),validation_tokens=int(n),full_nll=full/n,legal_nll=legal/n if not violations else None,
             legal_mass=mass/n if not violations else None,full_top1=correct/n,legal_top1=cle/n if not violations else None)
        evaluated[arm]=res
        print(res,flush=True)
    dump(dest/"receipt.json",dict(device="CPU",seed=SEED,arms=evaluated,seconds=perf_counter()-started,
         torch=torch.__version__,threads=torch.get_num_threads(), I13_validation_violations=len(violations)))

@torch.inference_mode()
def generate(arm, panel):
    model=Predictor(arm,ar.load(CP,"cpu"))
    checkpoint=DATA/"training"/f"{arm}.pt"
    h=sha(CP)
    if arm not in ("B0","B1"):
        receipt=load(DATA/"training/receipt.json")
        if arm not in receipt["arms"]:
            raise ValueError(f"No trained {arm} checkpoint")
        h=sha(checkpoint)
        assert h==receipt["arms"][arm]["checkpoint_sha"]
        model.load_state_dict(torch.load(checkpoint,weights_only=True,map_location="cpu"),strict=True)
    model.eval()
    dest=DATA/"discovery"/"arms"
    dest.mkdir(exist_ok=True,parents=True)
    begin=perf_counter()
    physical=0
    row_steps=0
    with (dest/f"{arm}.jsonl").open("x",buffering=1) as f:
        for start in range(0,len(panel),3):
            batch=panel[start:start+3]
            prop=torch.tensor([t["cond"] for t in batch for _ in range(8)],dtype=torch.float32)
            traces=[[] for _ in prop]
            states=[Prefix(C2) for _ in prop]
            masks=Masks(C2)
            stops=["LENGTH"]*len(prop)
            active=list(range(len(prop)))
            uniforms=np.concatenate([np.random.default_rng(int(key("P225 paired AR",t["id"])[:15],16))
                 .random((8,WINDOW)) for t in batch],axis=0)
            bstart=perf_counter()
            for j in range(WINDOW):
                x=torch.tensor([[ar.BOS,*traces[k]] for k in active])
                extra=None
                if arm in ("I12","B4"):
                    extra=torch.tensor([features(states[k],j) if arm=="I12" else placebo(j) for k in active])
                z=model(x,prop[active],extra)
                if extra is None:
                    z=z[:,-1]
                physical+=1
                row_steps+=len(active)
                if arm!="B0":
                    mask=torch.ones_like(z,dtype=torch.bool)
                    for i,k in enumerate(active):
                        a=masks.allowed_ids(states[k],WINDOW-j)
                        if not a:
                            stops[k]="DEAD_PREFIX"
                            a=(ar.EOS,)
                        mask[i,list(a)]=False
                    z=z.masked_fill(mask,-torch.inf)
                probs=z.softmax(-1).double().cumsum(-1)
                probs[:,-1]=1.
                w=(probs<torch.from_numpy(uniforms[active,j])[:,None]).sum(-1).tolist()
                next_active=[]
                for k,token in zip(active,w,strict=True):
                    if token==ar.EOS:
                        if stops[k]!="DEAD_PREFIX":
                            stops[k]="EOS"
                    else:
                        traces[k].append(token)
                        if arm!="B0":
                            states[k].append(TOKENS[token])
                        next_active.append(k)
                active=next_active
                if not active:
                    break
            wall=(perf_counter()-bstart)/len(prop)
            for t_idx,t in enumerate(batch):
                for j in range(8):
                    k=t_idx*8+j
                    trace=traces[k]
                    words=[TOKENS[i] for i in trace]
                    text=" ".join(words)
                    atom=[]
                    for word in words:
                        if word not in C2.elements:
                            break
                        atom.append(word)
                    native=bool(stops[k]=="EOS" and text and C2.native(text))
                    c2_pass=bool(stops[k]=="EOS" and words and c2(words))
                    if arm!="B0" and stops[k]=="EOS":
                        assert c2_pass
                    status="ACCEPTED" if native else "REJECTED"
                    rec=dict(row_id=f"P225:{arm}:{t['id']}:{j}",target_id=t["id"],draw_index=j,
                         task="discovery",arm=arm, step=STEPS if arm not in ("B0","B1") else 0,
                         condition=dict(formation_energy_per_atom=t["e"]),reference_gap=t["b"],
                         target_system="UNKNOWN", atom_symbols=atom,composition=",".join(sorted(atom)),
                         slices=text if status=="ACCEPTED" else "",raw_slices=text,logical_tokens=len(trace),tokens=trace,
                         prompt=[], sampling_seed=int(key("P225 paired AR",t["id"])[:15],16),
                         policy=arm,status=status,native_pass=native,c2_pass=c2_pass,
                         reconstruction_seed=int(key("P225 P96",text)[:8],16)%2**31,
                         completion_s=wall,terminal=stops[k],checkpoint_sha=h)
                    f.write(json.dumps(rec)+"\n")
            print(arm,start+len(batch),len(panel),perf_counter()-begin,flush=True)
    dump(dest/f"{arm}.json",dict(arm=arm,wall_s=perf_counter()-begin,forwards=physical,row_steps=row_steps,
         requests=len(panel)*8,file_sha=sha(dest/f"{arm}.jsonl"),checkpoint_sha=h,device="CPU"))

def combine():
    dest=DATA/"discovery"
    results=[]
    with (dest/"raw.jsonl").open("x") as f:
        for arm in ARMS:
            p=dest/"arms"/f"{arm}.jsonl"
            if not p.is_file():
                continue
            r=load(p.with_suffix(".json"))
            assert r["file_sha"]==sha(p)
            f.write(p.read_text())
            results.append(r)
    dump(dest/"generation_receipt.json",dict(output_sha=sha(dest/"raw.jsonl"),arms=results,
         requests=sum(a["requests"] for a in results),device="CPU"))

if __name__=="__main__":
    action=sys.argv[1]
    if action=="generate":
        check_locks()
        torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS","1")))
        panel=load(AUDIT/"Discovery_panel.json")
        for arm in sys.argv[2:]:
            if arm in ("B0","B1") or (DATA/"training"/f"{arm}.pt").is_file():
                generate(arm,panel)
    else:
        {"prepare":prepare,"train":train,"combine":combine}[action]()
