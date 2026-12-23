"""Finite natural-failure actions. Controls and adaptive moves respect the same C2."""
from collections import Counter
from random import Random
from time import perf_counter

from formal173 import native_conditions
from periodic166 import parse
from lab268 import C2, TOKENS, WINDOW, EOS, new_mask, new_state
from p400_common import OUT,key,put,read,table


def terminal(ids):
    state=new_state()
    mask=new_mask()
    for i,t in enumerate([*ids,EOS]):
        if t not in mask.allowed_ids(state,WINDOW-i):
            return False
        state.append(TOKENS[t])
    return True


def clause(words):
    _,atoms,edges,_=parse(words)
    return sorted(set(native_conditions(atoms,edges)))


def raw_candidates(raw):
    toks=[C2.stoi[v] for v in raw.split()]
    state=new_state()
    steps=[]
    m=new_mask()
    for i,w in enumerate(toks):
        if state.phase=="image":
            steps.append((i,tuple(v for v in m.allowed_ids(state,WINDOW-i) if v!=w)))
        state.append(TOKENS[w])
    orig=set(clause(raw))
    # Last six edges are frozen action support for the adaptive policy only.
    steps=steps[-6:][::-1]
    result=[]
    for distance,(i,tags) in enumerate(steps):
        for token in tags:
            v=toks[:i]+[token]+toks[i+1:]
            s=" ".join(TOKENS[w] for w in v)
            failures=clause(s)
            result.append(dict(raw=s,toks=v,position=i,distance=distance,token=TOKENS[token],
                               residual=failures,mended=len(orig-set(failures))))
    return toks,sorted(orig),result


def actions_for(case, record, options, shared_time, mode, limit=26):
    latest=[o for o in options if o["distance"]==0]
    short=[o for o in options if o["distance"]<3]
    base=dict(fixed=latest,random=Random(int(key("p398 random:"+case)[:16],16)).sample(short,len(short)),
              clause=sorted(short,key=lambda x:(len(x["residual"]),-x["mended"],x["distance"],x["token"])))
    pool=list(options) if mode=="adaptive" else list(base[mode])
    attempts=[]
    outputs=[]
    rejected=Counter()
    shared=max(shared_time,0)
    t=perf_counter()
    C2.native.cache_clear()
    for i in range(limit):
        if not pool:break
        if mode=="adaptive":
            # Update the local move queue from the failures observed in this request.
            rank=lambda o:(len(o["residual"])+.35*rejected[o["position"]],-.35*o["mended"],
                          o["distance"],o["token"])
            choice=min(pool,key=rank);pool.remove(choice)
        else:
            choice=pool.pop(0)
        allowed=terminal(choice["toks"])
        accepted=bool(allowed and C2.native(choice["raw"]))
        attempts.append({k:choice[k] for k in ("raw","position","distance","token","residual","mended")}|
                      dict(attempt=i+1,native=accepted,c2=allowed,cumulative_seconds=shared+perf_counter()-t))
        if accepted:
            rid=case+"@repair:"+key(choice["raw"])[:20]
            outputs.append(dict(id=rid,raw=choice["raw"],seed=record["reconstruction_seed"],
              target=record["target_id"],eligible=True,kind="repair",position=choice["position"],source=case,
              cpu_to_candidate=shared+perf_counter()-t))
            if mode!="adaptive" or len(outputs)>=2:break
            pool=[p for p in pool if p["position"]!=choice["position"]]
        else:
            rejected[choice["position"]]+=1
    return dict(plan=outputs,attempts=attempts,total_routine_s=shared+perf_counter()-t)


def main():
    inputs=read(OUT/"manifests/c_inputs.json")
    all_jobs={}
    stage={}
    csv=[]
    replay=[]
    for entry in inputs:
        case=entry["id"]
        rf=entry["failure"]
        t=perf_counter()
        toks,orig,candidates=raw_candidates(rf["slices"])
        assert terminal(toks) and not C2.native(rf["slices"]),case
        setup=perf_counter()-t
        info={}
        for mode in ("fixed","random","clause","adaptive"):
            collection=actions_for(case,rf,candidates,setup,mode)
            info[mode]=collection
            for r in collection["plan"]:
                all_jobs[r["id"]]=r
            csv.extend(dict(id=case,scope=entry["scope"],method=mode,initial_clauses="|".join(orig),**x)
                       for x in collection["attempts"])
        ids=[r["record_id"] for r in entry["rerolls"]]
        for r in entry["rerolls"]:
            rid=r["record_id"]
            all_jobs[rid]=dict(id=rid,raw=r["slices"],seed=r["reconstruction_seed"],eligible=r["terminal"]=="EOS_FINISHED"
                               and r["readout_status"]=="OK" and bool(r["slices"]),
                               target=entry["target"],source=case,kind="reroll")
            replay.append(dict(cohort=entry["cohort"],weight=entry["weight"],row=r))
        stage[case]=dict(action=info,reroll=ids,original_clauses=orig)
    registry=OUT/"P398_counterexample_recovery_confirmation"
    put(OUT/"raw/c_action_plan.json",stage)
    put(OUT/"manifests/c_rebuild_jobs.json",list(all_jobs.values()))
    put(OUT/"manifests/c_redraw_tape.json",replay)
    table(registry/"P398_Repair_Action_Registry.csv",csv)
    print("natural targets",len(inputs),"P96 endpoint attempts",len(all_jobs),flush=True)


if __name__=="__main__":
    main()
