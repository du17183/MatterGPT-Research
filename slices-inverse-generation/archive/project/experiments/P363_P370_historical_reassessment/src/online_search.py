"""True frozen online search smoke. It never reads retrospective endpoints."""
import csv
from dataclasses import dataclass
import json
import random
from pathlib import Path
from time import perf_counter

import torch
from generate115 import setup, tensor_inputs
from mask30 import Masks, Prefix

OUT = Path(__file__).resolve().parents[1]
P116 = OUT.parent / "P116_independent_target_generalization"
BUDGET = 5000
BEAM = 4

@dataclass
class PathScore:
    tokens: tuple
    logp: float = 0.0

def state_at(tokens, grammar, mask):
    state = Prefix(grammar)
    for p, token in enumerate(tokens):
        if token not in mask.allowed_ids(state, 415-p):
            raise ValueError((p, token))
        state.append(grammar.itos[token])
    return state

def shortlist(options, rule):
    if rule == "beam":
        return sorted(options,key=lambda x:(-x[1],x[0].tokens))[:BEAM]
    frontier = [x for x in options if not any(y[1] >= x[1] and y[2] <= x[2] and
                   (y[1] > x[1] or y[2] < x[2]) for y in options)]
    frontier.sort(key=lambda x:(x[2],-x[1],x[0].tokens))
    chosen = {x[0].tokens for x in frontier[:BEAM]}
    return frontier[:BEAM] + sorted((x for x in options if x[0].tokens not in chosen),
                                    key=lambda x:(-x[1],x[0].tokens))[:max(0,BEAM-len(frontier))]

@torch.inference_mode()
def run(model, grammar, record, rule):
    mask = Masks(grammar)
    bos,eos = grammar.stoi[">"],grammar.stoi["<"]
    root = PathScore(tuple(record["prompt"]))
    prop, sym = tensor_inputs([record],grammar,"cpu")
    active = [root] * (BEAM if rule == "iid" else 1)
    rng = random.Random(int(record["rng"]))
    cost = rows = calls = 0
    finished = []
    now = perf_counter()
    while active:
        width = max(len(x.tokens)+1 for x in active)
        if width > 415 or cost + width*len(active) > BUDGET:
            break
        x = torch.tensor([[bos,*r.tokens,*([eos]*(width-len(r.tokens)-1))] for r in active])
        z = model(x, prop=prop.expand(len(active),-1), sym=sym.expand(len(active),-1))[0]
        cost += x.numel()
        rows += len(active)
        calls += 1
        options = []
        for index, item in enumerate(active):
            support = mask.allowed_ids(state_at(item.tokens,grammar,mask),415-len(item.tokens))
            if not support:
                continue
            v = [(int(t),float(z[index,len(item.tokens),t])/0.9) for t in support]
            v.sort(key=lambda q:(-q[1],q[0]))
            v = v[:50]
            prob = torch.softmax(torch.tensor([a for _,a in v],dtype=torch.float64),0)
            size = int((prob.cumsum(0) < .9).sum())+1
            v = v[:size]
            p = prob[:size] / prob[:size].sum()
            if rule == "iid":
                u = rng.random()
                i = next((i for i,q in enumerate(p.cumsum(0)) if q >= u),len(p)-1)
                expanded = [(v[i][0],float(p[i].log()))]
            else:
                expanded = [(token,float(w.log())) for (token,_),w in zip(v[:BEAM],p[:BEAM],strict=True)]
            for token,logp in expanded:
                candidate = PathScore(item.tokens+(token,), item.logp+logp)
                prefix = state_at(candidate.tokens,grammar,mask)
                option = (candidate, candidate.logp/max(1,len(candidate.tokens)-len(root.tokens)),
                          prefix.n-prefix.coverage_bits.bit_count())
                options.append(option)
        chosen = options if rule=="iid" else shortlist(options,rule)
        active = []
        for item,_,_ in chosen:
            if item.tokens[-1] == eos:
                finished.append(item)
            elif len(item.tokens) < 415:
                active.append(item)
    strings = [" ".join(grammar.itos[t] for t in item.tokens[:-1]) for item in finished]
    native = [s for s in strings if grammar.native(s)]
    return dict(arm=rule,target=record["target_id"],cap_input_slots=BUDGET,
                actual_input_slots=cost,logical_rows=rows,physical_forwards=calls,wall_s=perf_counter()-now,
                finished=len(strings),unique_native_strings=len(set(native)), strings=strings, native=native,
                unfinished=len(active),CIF_quality="NOT_EVALUATED")

def main():
    torch.set_num_threads(1)
    lock = json.loads((P116/"manifests/experiment_lock.json").read_text())
    active = next(m for m in lock["models"] if m["training_seed"] == 9301)
    model, grammar, _ = setup(lock,active,"cpu")
    model.eval()
    candidates = json.loads((P116/lock["panels"]["pilot"]["request_path"]).read_text())
    candidates = [r for r in candidates if r["training_seed"]==9301 and r["draw_index"]==0]
    candidates.sort(key=lambda r:(len(r["atom_symbols"]),r["target_id"]))
    receipts = []
    for candidate in candidates[:2]:
        for arm in ("iid","beam","pareto_beam"):
            receipts.append(run(model,grammar,candidate,arm))
            print({k:v for k,v in receipts[-1].items() if k not in {"strings","native"}},flush=True)
    (OUT/"raw/online_search.json").write_text(json.dumps(dict(weight=active["sha256"],receipts=receipts),indent=2))
    simple = [{k:v for k,v in r.items() if k not in {"strings","native"}} for r in receipts]
    with (OUT/"P365_Online_Search_Smoke.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(simple[0]))
        w.writeheader()
        w.writerows(simple)

if __name__ == "__main__":
    main()
