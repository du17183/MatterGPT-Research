"""Evaluate C2-safe local proposals on natural recorded P113 failures."""
from collections import Counter
from random import Random
from time import perf_counter

from formal173 import native_conditions
from periodic166 import parse
from lab268 import C2, TOKENS, WINDOW, EOS, state_at, new_mask
from combo387 import OUT, key, put, read, table


def clause_results(words):
    _,species,edges,_=parse(" ".join(words))
    return tuple(native_conditions(species,edges))


def encode(text):
    return [C2.stoi[x] for x in text.split()]


def validate(tokens):
    mask=new_mask()
    for i,t in enumerate([*tokens,EOS]):
        if t not in mask.allowed_ids(state_at(tokens[:i]),WINDOW-i):
            return False
    return True


def candidate_options(text):
    ts=encode(text)
    positions=[i for i in range(len(ts)-1,max(0,len(ts)-10)-1,-1) if state_at(ts[:i]).phase=="image"][:3]
    initial=set(clause_results(text.split()))
    assert validate(ts)
    assert not C2.native(text)
    options=[]
    m=new_mask()
    for pos in positions:
        opts=m.allowed_ids(state_at(ts[:pos]),WINDOW-pos)
        for replacement in opts:
            if replacement==ts[pos]:continue
            repaired=ts[:pos]+[replacement]+ts[pos+1:]
            result=[TOKENS[x] for x in repaired]
            why=clause_results(result)
            options.append(dict(toks=repaired, text=" ".join(result), position=pos, replacement=TOKENS[replacement],
                priority=(len(why),len(set(why)&initial),-pos,replacement), remaining_clauses=why))
    return sorted(initial), options


def main():
    panel=read(OUT/"manifests/panel.json")
    records=[]
    jobs={}
    ledger=[]
    for target,rr in panel.items():
        for row in rr:
            request=row["record_id"]
            if not row["natural_native_fail"]:continue
            t0=perf_counter()
            try:
                reasons,options=candidate_options(row["slices"])
            except (AssertionError,KeyError,IndexError,ValueError,TypeError) as e:
                records.append(dict(request=request,target=target,scope="natural failure",
                    method="all",result="INTERFACE_REJECTED",error=repr(e),search_s=perf_counter()-t0))
                continue
            prep_s=perf_counter()-t0
            assert options
            recent=max(x["position"] for x in options)
            base_order=sorted(options,key=lambda x:(-x["position"],x["replacement"]))
            controls={"fixed":[x for x in base_order if x["position"]==recent],
                "random":Random(int(key("collision:"+request)[:16],16)).sample(base_order,len(base_order)),
                "clause":sorted(options,key=lambda x:x["priority"])}
            for method,ordering in controls.items():
                C2.native.cache_clear()
                started=perf_counter()
                decision=dict(request=request,target=target,scope="natural failure",draw=row["draw_index"],
                              method=method,original_clauses="|".join(reasons),choices=len(ordering))
                for i,x in enumerate(ordering[:26],1):
                    ok=validate(x["toks"]) and C2.native(x["text"])
                    ledger.append(dict(request=request,method=method,attempt=i,position=x["position"],
                        replacement=x["replacement"],text=x["text"],remaining_clauses=list(x["remaining_clauses"]),
                        native=ok))
                    if not ok:continue
                    rid=request+"@repair:"+key(x["text"])[:18]
                    jobs[rid]=dict(id=rid,raw=x["text"],seed=row["reconstruction_seed"],target=target,eligible=True)
                    decision.update(result="NATIVE_ACCEPT",id=rid,options_checked=i,position=x["position"],text=x["text"])
                    break
                else:
                    decision.update(result="EXHAUSTED",options_checked=min(26,len(ordering)))
                decision.update(search_s=prep_s+perf_counter()-started)
                records.append(decision)
    put(OUT/"manifests/repair_jobs.json",list(jobs.values()))
    put(OUT/"raw/repair_action_ledger.json",ledger)
    put(OUT/"raw/repair_decisions.json",records)
    table(OUT/"P388_BC_combination/P388_Recovery_Policy.csv",records)
    print("repair choices",Counter((r["method"],r["result"]) for r in records),"unique admissible endpoints",len(jobs),flush=True)


if __name__=="__main__":
    main()
