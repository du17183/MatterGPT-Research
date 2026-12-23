"""Factorial policy execution using real, paired P96 service and evaluation measurements."""
from collections import defaultdict
from itertools import combinations, product
from math import exp
from pathlib import Path
from statistics import mean
from time import perf_counter

import numpy as np

from combo387 import OUT, csvrows, key, put, read, sha, table

CFG=read(OUT/"manifests/policy_constants.json")
R=CFG["slots"]
ARMS={"A0":(0,0,0),"A1":(1,0,0),"A2":(0,1,0),"A3":(0,0,1),
      "A4":(1,1,0),"A5":(1,0,1),"A6":(0,1,1),"A7":(1,1,1)}
FIELD="selected_unique"
D4_DIR=OUT/"P389_BD_CD_combinations"
BC_DIR=OUT/"P388_BC_combination"
BCD_DIR=OUT/"P390_BCD_joint_algorithm"


def graph(raw):
    ws=raw.split()
    idx=next((i for i,w in enumerate(ws) if w.isascii() and w.isdecimal()),len(ws))
    ans=set()
    for u,v,img in zip(ws[idx::3],ws[idx+1::3],ws[idx+2::3]):
        a,b=int(u),int(v)
        if a>b:
            a,b=b,a
            img=img.translate(str.maketrans("+-","-+"))
        ans.add((a,b,img))
    return ans


def estimate(j,b,ref):
    a=len(ref["atom_symbols"])
    e=len(j["edges"])
    v=CFG["reconstruction_base_seconds"]+CFG["seconds_per_atom"]*a+CFG["seconds_per_edge"]*e
    return v*(CFG["b_cost_factor"] if b else 1.)


def gain(x,h):
    if not h:return 1.
    d=min(1.-len(x&v)/max(1,len(x|v)) for v in h)
    return max(CFG["minimum_novelty_multiplier"],d)


def build_quality(stocks,panel):
    from geometry38 import metric, profile
    from metrics111 import same_comp, structure_hash
    from pymatgen.core import Structure
    from reference65 import matcher,pair
    p0=read(OUT/"raw/properties_P0.json") if (OUT/"raw/properties_P0.json").is_file() else {}
    aln=read(OUT/"raw/properties_ALIGNN.json") if (OUT/"raw/properties_ALIGNN.json").is_file() else {}
    sites=read(OUT/"raw/property_jobs.json")
    truth={}
    for tar,rr in panel.items():
        seed=rr[0]
        truth[tar]=seed
        assert all((r["condition"],r["reference_gap"],r["composition"])==
                   (seed["condition"],seed["reference_gap"],seed["composition"]) for r in rr)
    by=defaultdict(set)
    for rec in stocks:
        for r in rec["arm"].values():
            if r and r.get("cif_sha") in sites and r["status"]=="UNIQUE_CIF":
                by[rec["target"]].add(r["cif_sha"])
    evidence={}
    errors=[]
    mm=matcher()
    for tar,digests in by.items():
        t=truth[tar]
        classes=[]
        vectors={}
        scores={}
        for digest in sorted(digests):
            astart=perf_counter()
            s=Structure.from_dict(read(sites[digest]["structure_json"]))
            same=same_comp(s,t["atom_symbols"])
            try:
                vectors[digest]=profile(s)
                standard=structure_hash(s)
            except (ValueError,RuntimeError,TypeError,ArithmeticError,IndexError,KeyError) as e:
                errors.append(dict(target=tar,cif_sha=digest,error=repr(e)))
                standard=None
            eid=None
            if same:
                for i,ref in enumerate(classes):
                    try:
                        matched,one=pair(mm,s,ref)
                    except (ValueError,RuntimeError,TypeError,ArithmeticError,IndexError,KeyError) as e:
                        errors.append(dict(target=tar,cif_sha=digest,error=repr(e),kind="E3"))
                        continue
                    if matched:
                        eid=i
                        break
                if eid is None:
                    eid=len(classes)
                    classes.append(s)
            x=p0.get(digest,{})
            y=aln.get(digest,{})
            v=x.get("P0")
            ef=y.get("eform")
            gap=y.get("gap")
            target=t["condition"]["formation_energy_per_atom"]
            ps=abs(target-v) if v is not None else None
            ee=abs(target-ef) if ef is not None else None
            ge=abs(t["reference_gap"]-gap) if gap is not None else None
            scores[digest]=dict(valid=same,score=exp(-ps/.35) if ps is not None else None,P0=v,P0_error=ps,
                eform=ef,gap=gap,eform_hit=ee is not None and ee<=.35,gap_hit=ge is not None and ge<=.50,
                joint=ee is not None and ge is not None and ee<=.35 and ge<=.50,
                fingerprint=digest in vectors,e3=eid,standard_sha=standard,
                p0_s=x.get("seconds"),alignn_s=y.get("seconds"),structure_s=perf_counter()-astart)
        distance={}
        if vectors:
            ds=list(vectors)
            v,_=metric([vectors[d] for d in ds])
            v=np.clip((v+v.T)/2,0,1)
            np.fill_diagonal(v,0)
            distance={d:{e:float(v[i,j]) for j,e in enumerate(ds)} for i,d in enumerate(ds)}
        evidence[tar]=dict(scores=scores,distance=distance)
    put(OUT/"raw"/"match_and_fingerprint_audit.json",dict(errors=errors,evidence=evidence))
    return evidence


def replay(tar, name, flags, pool, stock, repair, quality, mode, generation, pair_controls=None):
    from select111 import take
    b,c,d=flags
    solver="B6" if b else "B1"
    fixed=mode=="fixed_candidate"
    budget=float("inf") if fixed else CFG["fixed_cpu_seconds_per_target"]
    physical=mode=="fixed_total_CPU"
    by={x["record_id"]:x for x in pool}
    draws=list(pool)
    bank=list(draws[5:])
    selected_endpoints=[]
    seen=[]
    actions=[]
    paid=0.
    terminal=False
    counters=defaultdict(float)
    reserve_for_selection=.01 if not fixed else 0.
    scores=quality["scores"]
    elapsed_policy=0.

    def event(job,why,prep=0.):
        nonlocal paid,terminal
        r=job["arm"][solver]
        if not r:
            raise RuntimeError(f"Missing receipt: {job['id']}/{solver}")
        v=scores.get(r.get("cif_sha"),{}) if r["status"]=="UNIQUE_CIF" else {}
        x=sum(float(v.get(k) or 0.) for k in ("p0_s","alignn_s","structure_s"))
        available=generation.get(job["id"]) if why!="repair" else None
        observed_gen=float(available["seconds"]) if available and available["sha_match"]=="True" else 0.
        gen=observed_gen if physical else 0.
        needed=r["wall_s"]+x+prep+gen
        counters["attempts"]+=1
        counters["repair" if why=="repair" else "reroll" if why=="reroll" else "initial"]+=1
        counters["p96"]+=bool(job["eligible"])
        counters["gen_s"]+=gen
        counters["observed_gen_s"]+=observed_gen
        counters["workflow_service_s"]+=needed
        counters["process_cpu_s"]+=float(r.get("cpu_s") or 0.)
        counters["function_values"]+=sum(int(q.get("materialized_f_values") or 0) for q in r.get("optimizer",[]))
        kept=paid+needed<=budget-reserve_for_selection
        actions.append(dict(target=tar,arm=name,mode=mode,id=job["id"],action=why,
            accounted_before=paid,service_s=needed,native_status=r["status"],credited=kept,cif_sha=r.get("cif_sha")))
        if kept:
            paid+=needed
            selected_endpoints.append(dict(id=job["id"],cif_sha=r.get("cif_sha"),valid=v.get("valid",False),
                score=v.get("score"),P0_error=v.get("P0_error"),fingerprint=v.get("fingerprint",False),
                e3=v.get("e3"),joint=v.get("joint",False),eform_hit=v.get("eform_hit",False),gap_hit=v.get("gap_hit",False)))
            if v.get("valid"):
                seen.append(job["edges"])
        else:
            terminal=True
            paid=budget-reserve_for_selection
        return kept and v.get("valid",False)

    def afford(cost):
        return paid + cost + CFG["admission_buffer_seconds"] <= budget

    def initial_estimate(job,request):
        if not physical:
            return estimate(job,b,request)
        # At selection time a reserve draw has not yet been generated.
        atoms=len(request["atom_symbols"])
        base=CFG["reconstruction_base_seconds"]+CFG["seconds_per_atom"]*atoms+3*CFG["seconds_per_edge"]*atoms
        return base*(CFG["b_cost_factor"] if b else 1.)+1.

    def repair_after(orig):
        nonlocal paid,elapsed_policy,terminal
        ts=perf_counter()
        c_method=pair_controls or "clause"
        rd=repair.get((orig["record_id"],c_method))
        if not rd:return
        rjob=stock.get(rd.get("id"))
        if not rjob or not afford(estimate(rjob,b,orig)+rd["search_s"]):
            paid=min(budget,paid+rd["search_s"])
            counters["diagnostic_only_s"]+=rd["search_s"]
            counters["native_checks"]+=rd["options_checked"]
            elapsed_policy+=perf_counter()-ts
            if paid>=budget:
                terminal=True
            return
        eq=estimate(rjob,b,orig)+rd["search_s"]
        utility=CFG["repair_success_prior"]*(gain(rjob["edges"],seen) if d else 1.)/eq
        next_row=bank[0] if bank else None
        next_job=stock[next_row["record_id"]] if next_row else None
        alternative=(CFG["reroll_success_prior"]/initial_estimate(next_job,next_row)) if next_job else 0.
        if d and seen:
            # The next draw is unobserved, so give it a fixed diversity prior.
            alternative*=.75
        prefer=not next_job or utility>=alternative or pair_controls in {"fixed","random","clause"}
        counters["native_checks"]+=rd["options_checked"]
        elapsed_policy+=perf_counter()-ts
        if prefer:
            event(rjob,"repair",rd["search_s"])
        else:
            paid=min(budget,paid+rd["search_s"])
            counters["diagnostic_only_s"]+=rd["search_s"]
            if paid>=budget:terminal=True
            if not fixed and not terminal:
                nxt=bank.pop(0)
                event(stock[nxt["record_id"]],"reroll")

    for rr in draws[:5]:
        job=stock[rr["record_id"]]
        if terminal or not afford(initial_estimate(job,rr)):break
        ok=event(job,"initial")
        if c and not ok and not terminal and rr["natural_native_fail"]:
            repair_after(rr)
    if not fixed:
        while bank and not terminal:
            if pair_controls=="preselect":
                # Frozen pre-generated candidates only. A true upstream total-budget
                # experiment must account for acquiring every sequence that is inspected.
                option=min(bank,key=lambda rr:estimate(stock[rr["record_id"]],b,rr)/
                    max(.1,gain(stock[rr["record_id"]]["edges"],seen)))
                bank.remove(option)
                rr=option
            else:
                rr=bank.pop(0)
            j=stock[rr["record_id"]]
            if not afford(initial_estimate(j,rr)):break
            ok=event(j,"reroll")
            if c and not ok and not terminal and rr["natural_native_fail"]:
                repair_after(rr)
    elapsed=perf_counter()
    valid=[x for x in selected_endpoints if x["valid"]]
    raw_unique=len({x["e3"] for x in valid})
    if len(selected_endpoints)<R:
        for i in range(R-len(selected_endpoints)):
            selected_endpoints.append(dict(id=f"empty:{i}",cif_sha=None,valid=False,score=None,P0_error=None,
                                           fingerprint=False,e3=None,joint=False,eform_hit=False,gap_hit=False))
    dist=quality["distance"]
    matrix=[[dist.get(x["cif_sha"],{}).get(y["cif_sha"],0.) for y in selected_endpoints] for x in selected_endpoints]
    indices, ledger=take(selected_endpoints,matrix,"D1" if pair_controls=="D1" else "D4" if d else "D2",R,9301,tar)
    pick=[selected_endpoints[i] for i in indices]
    unq=len({x["e3"] for x in pick if x["valid"]})
    sel_s=perf_counter()-elapsed
    billed=paid+elapsed_policy+sel_s
    stop_selection=billed>budget
    if stop_selection:
        unq=0
        pick=[x|dict(valid=False,joint=False,eform_hit=False,gap_hit=False) for x in pick]
    data=dict(target=tar,arm=name,mode=mode,B=b,C=c,D4=d,raw_unique=raw_unique,selected_unique=unq,
        valid=sum(x["valid"] for x in pick),selection_time_s=sel_s,logical_cpu_s=billed,budget_overrun=counters["workflow_service_s"]>budget,
        cut_selection=stop_selection,joint=sum(x["joint"] for x in pick)/R,formation=sum(x["eform_hit"] for x in pick)/R,
        band_gap=sum(x["gap_hit"] for x in pick)/R,diversity=mean(matrix[i][j] for i,j in combinations(indices,2)),
        selected_ids="|".join(x["id"] for x in pick), repairs=int(counters["repair"]), rerolls=int(counters["reroll"]),
        initial=int(counters["initial"]),p96_calls=int(counters["p96"]), functions=int(counters["function_values"]),
        native_checks=int(counters["native_checks"]), measured_gen_s=counters["gen_s"],
        observed_generation_s=counters["observed_gen_s"], gpu_s=0,
        cpu_process_s=counters["process_cpu_s"], actual_service_s=counters["workflow_service_s"]+counters["diagnostic_only_s"])
    return data,actions


def paired(rows, pairs):
    rng=np.random.default_rng(CFG["bootstrap_seed"])
    out=[]
    for mode in sorted({r["mode"] for r in rows}):
        zz=defaultdict(dict)
        for r in rows:
            if r["mode"]==mode:zz[r["arm"]][r["target"]]=r
        for a,b,label in pairs:
            if a not in zz or b not in zz:continue
            targets=sorted(set(zz[a])&set(zz[b]))
            for metric in ("selected_unique","raw_unique","valid","joint","formation","band_gap","diversity","logical_cpu_s"):
                scores=np.array([zz[a][t][metric]-zz[b][t][metric] for t in targets],dtype=float)
                idx=rng.integers(0,len(targets),(CFG["bootstrap_n"],len(targets)))
                l,h=np.quantile(scores[idx].mean(axis=1),[.025,.975])
                out.append(dict(mode=mode,method=a,control=b,contrast=label,metric=metric,mean_delta=np.mean(scores),
                                lo95=l,hi95=h,n=len(targets),positive=np.count_nonzero(scores>0),negative=np.count_nonzero(scores<0)))
    return out


def main():
    panel=read(OUT/"manifests/panel.json")
    stocks=read(OUT/"raw/stocks.json")
    ds=read(OUT/"raw/repair_decisions.json")
    repair={(r["request"],r["method"]):r for r in ds if "options_checked" in r}
    st={r["id"]:r|dict(edges=graph(r["raw"])) for r in stocks}
    score_cache=OUT/"raw/match_and_fingerprint_audit.json"
    input_lock=OUT/"raw/match_and_fingerprint_source.json"
    files=[OUT/"raw/stocks.json",OUT/"manifests/panel.json",OUT/"raw/property_jobs.json"]
    files.extend(p for p in (OUT/"raw/properties_P0.json",OUT/"raw/properties_ALIGNN.json") if p.is_file())
    identity={str(p):sha(p) for p in files}
    if score_cache.is_file():
        assert read(input_lock)==identity
        q=read(score_cache)["evidence"]
    else:
        q=build_quality(stocks,panel)
        put(input_lock,identity)
    gfile=OUT/"raw/generation_cpu_cost.csv"
    g={r["id"]:r for r in csvrows(gfile)} if gfile.exists() else {}
    phases=["fixed_candidate","fixed_CPU_after_generation"]
    if len(g)==sum(len(rr) for rr in panel.values()) and all(r["sha_match"]=="True" for r in g.values()):
        phases.append("fixed_total_CPU")
    spec={**{a:(flags,None) for a,flags in ARMS.items()},
          "C_fixed":((1,1,0),"fixed"),"C_random":((1,1,0),"random"),"C_sorted":((1,1,0),"clause"),
          "CD_fixed":((0,1,1),"fixed"),"CD_random":((0,1,1),"random"),"CD_sorted":((0,1,1),"clause"),
          "BD_gate":((1,0,1),"preselect"),"BD_random":((1,0,0),"D1")}
    full,actions=[],[]
    for mode in phases:
        for tar,pool in panel.items():
            for name,(flags,control) in spec.items():
                if mode=="fixed_total_CPU" and control=="preselect":continue
                r,a=replay(tar,name,flags,pool,st,repair,q[tar],mode,g,control)
                full.append(r)
                actions.extend(a)
    table(BCD_DIR/"P390_8_Arm_Factorial_Results.csv",[r for r in full if r["arm"] in ARMS])
    table(BCD_DIR/"P390_Fixed_Candidate_Results.csv",[r for r in full if r["mode"]=="fixed_candidate" and r["arm"] in ARMS])
    table(BCD_DIR/"P390_Fixed_Budget_Results.csv",[r for r in full if r["mode"]!="fixed_candidate" and r["arm"] in ARMS])
    table(BCD_DIR/"P390_Compute_Cost.csv",[r for r in full if r["arm"] in ARMS])
    quality_fields=("target","arm","mode","raw_unique","selected_unique","valid","joint","formation","band_gap","diversity")
    table(BCD_DIR/"P390_Quality_Diversity_Analysis.csv",[{k:r[k] for k in quality_fields} for r in full])
    table(OUT/"raw/action_and_cost_ledger.csv",actions)
    blocked=[]
    for tar, rows in panel.items():
        inspected={a["id"] for a in actions if (a["mode"],a["target"],a["arm"])==
                   ("fixed_CPU_after_generation",tar,"BD_gate")}
        control={a["id"] for a in actions if (a["mode"],a["target"],a["arm"])==
                 ("fixed_CPU_after_generation",tar,"A5")}
        for row in rows[5:]:
            rid=row["record_id"]
            rec=st[rid]["arm"]["B6"]
            quality=q[tar]["scores"].get(rec.get("cif_sha"),{})
            blocked.append(dict(target=tar,id=rid,preselect_inspected=rid in inspected,reference_inspected=rid in control,
                                valid=quality.get("valid",False),e3=quality.get("e3"),
                                joint=quality.get("joint",False),p0_error=quality.get("P0_error")))
    table(D4_DIR/"P389_Preselection_Exclusions.csv",blocked)
    pairs=[("A7",b,"A7 vs "+b) for b in ("A0","A1","A2","A3","A4","A5","A6")]
    pairs += [("A4",b,"BC") for b in ("A0","A1","A2","C_fixed","C_random","C_sorted")]
    pairs += [("A5",b,"BD") for b in ("A1","A3","BD_random")]+[("BD_gate","A5","BD")]
    pairs += [("A6",b,"CD") for b in ("A0","A2","A3","CD_fixed","CD_random","CD_sorted")]
    effects=paired(full,pairs)
    for alias,folder,arms,i in (
        ("BC",BC_DIR,("A0","A1","A2","A4","C_fixed","C_random","C_sorted"),388),
        ("BD",D4_DIR,("A1","A3","A5","BD_gate","BD_random"),389),
        ("CD",D4_DIR,("A0","A2","A3","A6","CD_fixed","CD_random","CD_sorted"),389),
    ):
        table(folder/(f"P{i}_{alias}_Comparison.csv"),[r for r in full if r["arm"] in arms])
        table(folder/(f"P{i}_{alias}_Paired_Effects.csv"),[r for r in effects if r["contrast"]==alias])
    table(BC_DIR/"P388_Repair_Results.csv",[r for r in actions if r["action"]=="repair"])
    table(BC_DIR/"P388_Equal_Budget_Comparison.csv",[r for r in full if r["mode"]!="fixed_candidate" and
          r["arm"] in {"A0","A1","A2","A4","C_fixed","C_random","C_sorted"}])
    table(OUT/"P395_Equal_Budget_Comparison.csv",[r for r in full if r["mode"]!="fixed_candidate"])
    table(OUT/"P395_Paired_Effects.csv",effects)
    groups={(r["mode"],r["target"],r["arm"]):r for r in full}
    terms={"B×C×D4":{"A7":1,"A4":-1,"A5":-1,"A6":-1,"A1":1,"A2":1,"A3":1,"A0":-1},
           "B×C at D4=0":{"A4":1,"A1":-1,"A2":-1,"A0":1},
           "B×D4 at C=0":{"A5":1,"A1":-1,"A3":-1,"A0":1},
           "C×D4 at B=0":{"A6":1,"A2":-1,"A3":-1,"A0":1}}
    interaction=[]
    rng=np.random.default_rng(CFG["bootstrap_seed"])
    for mode in phases:
        for title,coeff in terms.items():
            for field in (FIELD,"raw_unique","joint","diversity"):
                y=np.asarray([sum(w*groups[(mode,tar,a)][field] for a,w in coeff.items()) for tar in sorted(panel)])
                ix=rng.integers(0,len(y),(CFG["bootstrap_n"],len(y)))
                ci=np.quantile(y[ix].mean(axis=1),[.025,.975])
                interaction.append(dict(mode=mode,term=title,metric=field,n=len(y),mean=np.mean(y),lo95=ci[0],hi95=ci[1]))
    table(BCD_DIR/"P390_Interaction_Analysis.csv",interaction)
    put(OUT/"raw"/f"policy_gate_inputs_{len(phases)}.json",dict(modes=phases,comparison_targets=len(panel),gpu_h=0,
        strict_pairs=sum(r["matching"] for r in stocks),all_pairs=len(stocks),
        p0_exists=(OUT/"raw/properties_P0.json").exists(),alignn_exists=(OUT/"raw/properties_ALIGNN.json").exists(),
        generation_exact=len(g)>0 and all(r["sha_match"]=="True" for r in g.values()),budget=CFG["fixed_cpu_seconds_per_target"]))
    print("policy comparison complete",phases,len(full),len(actions),flush=True)


if __name__=="__main__":
    main()
