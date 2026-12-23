"""Bounded P190 readout oracle. The historical graph and checkpoints are immutable."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
import hashlib
import json
import math
from pathlib import Path
from time import perf_counter

import numpy as np
import torch

from audit190 import A, DATA, ROOT, P189, VIEW189, csv_rows, flags, sorted_edges, node_cover
from codec184 import dump, sha, write_csv
from data189 import GAINS, GID, PAIRS, PID
from sample189 import model_for

MAX_EDITS=2
CANDIDATES=96
READOUT_BUDGET=24
P96_BUDGET=3
OUT=ROOT/"P190_failure_attribution"/"oracle"
MODES={"B3":"C1","B4":"C2_random"}


def physical(e):
    u,v,t=e
    return (u,v,min(t,tuple(-a for a in t))) if u==v else e


@torch.inference_mode()
def propose(model,r,symbols):
    g=sorted_edges(r["graph"])
    u=set(r["uncovered"])
    atoms=r["atom_labels"]
    n=len(atoms)
    a=torch.zeros((1,20),dtype=torch.long)
    a[0,:n]=torch.as_tensor([symbols[s] for s in atoms])
    channels=torch.zeros((1,210,27),dtype=torch.long)
    for i,j,t in g:
        channels[0,PID[i,j],GID[t]]=1
    existing={physical(e) for e in g}
    unc=[]
    for k,(i,j) in enumerate(PAIRS[:n*(n+1)//2]):
        if i not in u and j not in u:
            continue
        for s,t in enumerate(GAINS):
            if (i==j and not any(t)) or physical((i,j,t)) in existing:
                continue
            channels[0,k,s]=2
            unc.append((i,j,t,k,s))
    start=perf_counter()
    l,_=model(a,channels,torch.tensor([1/r["step_count"]]))
    logprobs=torch.nn.functional.logsigmoid(l).numpy()[0]
    elapsed=perf_counter()-start
    scores=sorted(((float(-logprobs[k,s]),(i,j,t)) for i,j,t,k,s in unc))
    candidates=[]
    encountered=set()
    def add(record):
        key=physical(record[1])
        if key in encountered or len(candidates)>=CANDIDATES:
            return
        candidates.append(record)
        encountered.add(key)
    # Preserve a range of endpoints and images before the remaining score-ranked positions.
    best_pair={}
    best_label={}
    for rec in scores:
        _,(i,j,t)=rec
        best_pair.setdefault((i,j),rec)
        best_label.setdefault(t,rec)
    for record in list(best_pair.values())+list(best_label.values())+scores:
        add(record)
    assert len(candidates)<=CANDIDATES
    return u,g,candidates,elapsed,len(unc)


def covers(edges,want):
    return set(want).issubset(i for u,v,t in edges for i in (u,v))


def prescreen(r,model,symbols):
    from gain179 import C2,as_words,c2
    started=perf_counter()
    want,g,candidates,forward_s,support=propose(model,r,symbols)
    n=len(r["atom_labels"])
    configs={}
    for size in range(1,MAX_EDITS+1):
        configs[size]=sorted((sum(row[0] for row in s),tuple(sorted(row[1] for row in s)))
                            for s in combinations(candidates,size) if covers(tuple(row[1] for row in s),want))
    trials=[]
    admitted=0
    a,b=iter(configs[1]),iter(configs[2])
    sequence=[]
    for _ in range(READOUT_BUDGET):
        for it in (a,b):
            config=next(it,None)
            if config is not None:
                sequence.append(config)
    keys=set()
    for v, (cost,changes) in enumerate(sequence[:READOUT_BUDGET],1):
        graph=tuple(sorted((*g,*changes)))
        assert not set(map(physical,changes)).intersection(map(physical,g))
        assert covers(graph,range(n))
        assert all(d>0 for d in node_cover(graph,n,reject_zero_loop=False))
        words=as_words((),r["atom_labels"],graph)
        text=" ".join(words)
        k=hashlib.sha256(text.encode()).hexdigest()
        assert k not in keys
        keys.add(k)
        t=perf_counter()
        c2_ok=c2(words)
        native_ok=C2.native(text) if c2_ok else None
        passed=bool(c2_ok and native_ok and admitted<P96_BUDGET)
        if passed:
            admitted+=1
        trials.append(dict(arm=r["baseline"],request=r["request"],target=r["target_id"],trial=v,edits=len(changes),
                           cost=cost,added=changes,generator_steps=r["step_count"],new_features=flags(graph,n),
                           rebuilt=passed,initial_missing=sorted(want),C2=c2_ok,native=native_ok,
                           text=text,seconds=perf_counter()-t))
        if admitted==P96_BUDGET:
            break
    meta=dict(arm=r["baseline"],request=r["request"],target=r["target_id"],missed=len(want),support_size=support,
              searched_pool=len(candidates),search_pool=[dict(edge=e,neg_logp=p) for p,e in candidates],
              cover_completions_by_edit_count={k:len(v) for k,v in configs.items()},
              attempts=len(trials),native_admitted=admitted,passes_precheck=admitted>0,CPU_eval_s=forward_s,
              selection_s=perf_counter()-started,checkpoint=r["checkpoint"])
    return meta,trials


def cpu_geometry(jobs):
    from pymatgen.core import Structure
    from replay95 import copies
    from reconstruct_resume184 import ColdWarmup
    from metrics111 import same_comp
    if not jobs:
        return [],dict(wall_s=0,workers=0)
    copies()
    workers=[ColdWarmup(OUT/"workers"/str(k)) for k in range(min(4,len(jobs)))]
    started=perf_counter()
    def worker_run(worker, rr):
        output=[]
        for row in rr:
            request=row["request"]
            seed=int(hashlib.sha256(request.encode()).hexdigest()[:7],16)
            folder=OUT/"cases"/row["arm"]/request/f"{row['trial']:02d}"
            data=worker.call(row["text"],seed,0,folder)
            cif=data.get("cif")
            good=data["status"]=="UNIQUE_CIF"
            composition_matches=False
            if good:
                assert sha(Path(cif))==data["cif_sha256"]
                cs=Structure.from_file(cif,primitive=False)
                composition_matches=same_comp(cs,row["atoms"])
                good=bool(composition_matches)
            case=dict(row,cif=cif,cif_sha=data.get("cif_sha256"),P96_status=data["status"],reasonable=good,
                     composition=composition_matches,reason=data.get("reason"),wall_s=data.get("wall_s",data.get("diagnostics",{}).get("release_wall_s",0)),
                     receipt=str(folder/("deadline.json" if data["status"]=="TIMEOUT" else "guarded_result.json")))
            dump(folder/"analysis_receipt.json",case)
            output.append(case)
            print(row["arm"],request,row["trial"],case["P96_status"],flush=True)
        return output
    try:
        with ThreadPoolExecutor(max_workers=len(workers)) as pool:
            list(pool.map(lambda w:w.start(),workers))
            warm=perf_counter()-started
            partitions=[pool.submit(worker_run,w,jobs[i::len(workers)]) for i,w in enumerate(workers)]
            outputs=[c for lane in partitions for c in lane.result()]
    finally:
        for w in workers:
            w.stop()
    return outputs,dict(wall_s=perf_counter()-started,prewarm_s=warm,workers=len(workers))


def summarize(meta,attempts,reconstructed,ledger):
    from pymatgen.core import Structure
    import networkx as nx
    from reference65 import matcher,pair
    compare=matcher()
    original=csv_rows(P189/"P189_CIF_Reconstruction_Results.csv")
    historical_time=csv_rows(P189/"P189_End_to_End_Efficiency.csv")
    structure={}
    verified={}
    errors=[]
    def get(cif,pin):
        if cif not in structure:
            if sha(Path(cif))!=pin:
                raise RuntimeError("CIF hash mismatch "+cif)
            structure[cif]=Structure.from_file(cif,primitive=False)
        return structure[cif]
    def fit(path0,pin0,path1,pin1):
        if path0==path1 or pin0==pin1:
            return True
        key=tuple(sorted((pin0,pin1)))
        if key not in verified:
            a,b=get(path0,pin0),get(path1,pin1)
            v,asymmetric=pair(compare,a,b)
            verified[key]=v
            if asymmetric:
                errors.append(dict(A=path0,B=path1,result="asymmetric not matched"))
        return verified[key]
    gains=[]
    cost_details=[]
    selection=[]
    for b,arm in MODES.items():
        selection_graph=nx.Graph()
        base=[r for r in original if r["arm"]==arm]
        old={r["request"]:r for r in base}
        group=defaultdict(list)
        for rec in base:
            if rec["reasonable_CIF"]=="True":
                group[rec["target_id"]].append(rec)
        geometry=defaultdict(list)
        for r in reconstructed:
            if r["arm"]==b:
                geometry[r["request"]].append(r)
        converted={r for r,cases in geometry.items() if any(q["reasonable"] for q in cases)}
        reps=defaultdict(list)
        edge_choice={}
        infos=[r for r in meta if r["arm"]==b]
        for m in infos:
            target=m["target"]
            request=m["request"]
            for rec in geometry[request]:
                if not rec["reasonable"]:
                    continue
                pin,cp=rec["cif_sha"],rec["cif"]
                duplicate=any(fit(rr["cif"],rr["cif_sha256"],cp,pin) for rr in group[target])
                rec["duplicate_of_existing_success"]=duplicate
                if duplicate:
                    continue
                for j,(other,other_pin) in enumerate(reps[target]):
                    if fit(cp,pin,other,other_pin):
                        break
                else:
                    j=len(reps[target])
                    reps[target].append((cp,pin))
                node=(target,j)
                selection_graph.add_edge(request,node)
                edge_choice.setdefault((request,node),rec)
        matching=nx.algorithms.bipartite.maximum_matching(selection_graph,top_nodes=set(x for x in selection_graph if isinstance(x,str)))
        chosen={x:edge_choice[(x,matching[x])] for x in matching if isinstance(x,str)}
        for m in infos:
            request=m["request"]
            report=chosen.get(request)
            options=[r for r in geometry[request] if r["reasonable"]]
            if report is None and options:
                report=options[0]
            selection.append(dict(arm=b,request=request,target=m["target"],missing=m["missed"],tried=m["attempts"],
                     P96_count=len(geometry[request]),passed_reasonable=request in converted,
                     added_unique=request in chosen,chosen_attempt=report["trial"] if report else None,
                     chosen_cif=report["cif"] if report else None))
        total=len(base)
        old_reasonable=len([r for r in base if r["reasonable_CIF"]=="True"])
        old_unique=len([r for r in base if r["unique"]=="True"])
        call=[r for r in reconstructed if r["arm"]==b]
        paid=sum(r["wall_s"] for r in call)+sum(r["selection_s"] for r in infos)
        ref=next(r for r in historical_time if r["arm"]==arm)
        serial_paid=(float(ref["P96_job_sum_s"])+float(ref["model_and_sampling_s"])+float(ref["serialization_and_C2_s"]))/total
        single_batch_bound=serial_paid+7*float(ref["model_and_sampling_s"])/total
        replacement_draws=paid/serial_paid
        affected={m["target"] for m in infos}
        n_novel=0
        n_valid=0
        for t in affected:
            for r in group[t]:
                n_valid+=1
                keep=not any(r["request"]!=s["request"] and fit(s["cif"],s["cif_sha256"],r["cif"],r["cif_sha256"]) for s in group[t])
                n_novel+=keep
        norm_n=8*len(affected)
        gains.append(dict(arm=b,requests=total,failures=total-old_reasonable,coverage_failures=len(infos),
               theory_all_fails_pp=100*(total-old_reasonable)/total,coverage_ceiling_pp=100*len(infos)/total,
               covered_readout_success=sum(r["passes_precheck"] for r in infos),P96_attempts=len(call),
               F_recoverable=len(converted),gained_unique=len(chosen),oracle_reasonable_gain_pp=100*len(converted)/total,
               oracle_unique_gain_pp=100*len(chosen)/total,baseline_reasonable=old_reasonable,
               baseline_unique=old_unique,post_oracle_reasonable=old_reasonable+len(converted),
               post_oracle_unique=old_unique+len(chosen),oracle_qualified_unique="NOT_APPLICABLE_NO_PROPERTY_TARGET"))
        cost_details.append(dict(arm=b,oracle_process_seconds=paid,P96_actual_worker_seconds=sum(r["wall_s"] for r in call),
                candidate_scoring_CIF_seconds_per_new_unique=paid/len(chosen) if chosen else None,
                per_independent_candidate_hot_est_s=serial_paid,single_batch_cost_est_s=single_batch_bound,
                reroll_count_hot_est=replacement_draws,affected_composition_count=len(affected),
                affected_observed_raw_rate=n_valid/norm_n if norm_n else None,
                affected_novel_leave_one_out_rate=n_novel/norm_n if norm_n else None,
                expected_reroll_reasonable_hot=paid/serial_paid*n_valid/norm_n if norm_n else None,
                expected_reroll_leave_one_out_unique_hot=paid/serial_paid*n_novel/norm_n if norm_n else None,
                status="ESTIMATE_ONLY" if norm_n else "NO_RECOVERABLE_GAP"))
    write_csv(A/"P190_Oracle_Repair_Upper_Bounds.csv",gains)
    write_csv(A/"P190_Oracle_Selection_Per_Request.csv",selection)
    write_csv(A/"P190_Oracle_Cost_Comparison.csv",cost_details)
    dump(OUT/"all_reconstructed.json",reconstructed)
    dump(DATA/"oracle_receipt.json",dict(gains=gains,geometry_memory=ledger,match_warnings=errors,eligible=len(meta),attempts=len(attempts)))


def main():
    torch.set_num_threads(2)
    OUT.mkdir()
    entries=json.loads((DATA/"P190_Oracle_Eligible.json").read_text())
    cfg=json.loads((P189/"data"/"domain.json").read_text())
    syms={s:i+1 for i,s in enumerate(cfg["elements"])}
    meta=[]
    attempts=[]
    jobs=[]
    for arm,code in MODES.items():
        model,digest=model_for(code,24000,dev="cpu")
        for r in entries:
            if r["baseline"]!=arm:
                continue
            assert digest==r["checkpoint"]
            header,trials=prescreen(r,model,syms)
            meta.append(header)
            attempts.extend(trials)
            jobs.extend(dict(a,atoms=r["atom_labels"]) for a in trials if a["rebuilt"])
            print("shortlist",arm,r["request"],header["missed"],header["native_admitted"],flush=True)
    assert len(jobs)<=P96_BUDGET*len(entries)
    dump(OUT/"proposal_pools.json",meta)
    dump(OUT/"prescreen_attempts.json",attempts)
    if attempts:
        write_csv(A/"P190_Oracle_Repair_Attempts.csv",attempts)
    else:
        write_csv(A/"P190_Oracle_Repair_Attempts.csv",[dict(status="NOT_RUN",reason="no coverage failure on selected baselines")])
    reconstructed,ledger=cpu_geometry(jobs)
    summarize(meta,attempts,reconstructed,ledger)
if __name__=="__main__":
    main()
