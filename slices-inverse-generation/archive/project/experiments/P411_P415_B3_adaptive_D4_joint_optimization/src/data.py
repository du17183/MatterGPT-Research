"""Authenticate archives and build an evaluator whose outcomes are hidden until reveal."""
import argparse
from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path
from time import perf_counter

from common import ARCHIVE, DIR, EX, FROZEN_D4, M, P116, P410, PROJECT, R, ROOT, hashes, key, read, rows, save, table, verify
from features import NAMES, observe

CHECKPOINT = "P407_evidence_audit_and_protocol/P407_Target_Manifest.csv"
MEASURED = "P408_C2_B3_system_factorial/P408_Reconstruction_Results.csv"

def split():
    old=rows(P410/CHECKPOINT)
    result=[]
    for category in ("A","B"):
        eligible=sorted((r for r in old if r["category"]==category and r["phase"]=="not_selected"),
                        key=lambda row:key("P414 split v1|"+row["target"]))
        assert len(eligible)==42
        chosen={r["target"] for r in eligible[:16]}
        for q in old:
            if q["category"]!=category: continue
            phase=("development" if q["phase"]=="formal" else "exclude_P410_pilot" if q["phase"]=="pilot"
                   else "policy_holdout" if q["target"] in chosen else "reserved")
            result.append(dict(target=q["target"],category=category,set=phase,p410_status=q["phase"],
                               composition=q["composition"],condition=q["condition"],gap=q["gap"],
                               prompt_sha256=q["prompt_sha256"],history="P116 archived external test; no new generative test"))
    assert Counter(r["set"] for r in result)=={"development":32,"exclude_P410_pilot":12,"policy_holdout":32,"reserved":52}
    table(DIR[411]/"P411_Development_Test_Split.csv",result)
    table(DIR[414]/"P414_Independent_Test_Manifest.csv",[r for r in result if r["set"]=="policy_holdout"])
    return result

def matcher():
    # Exact settings from P65 reference65.py; registry seals the source.
    from pymatgen.analysis.structure_matcher import StructureMatcher
    return StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=True,attempt_supercell=False)

def match_target(payload):
    """Outcome pair evaluator. Relationships are exposed only after both candidates finish."""
    from pymatgen.core import Structure
    target, endpoints=payload
    identities={q["geom_sha"]:q["structure_json"] for q in endpoints}
    objects={}
    for h, name in identities.items():
        path=Path(name)
        verify(path,h)
        objects[h]=Structure.from_dict(read(path))
    m=matcher()
    timings={}
    issues=[]
    evaluations=0
    for which in sorted({q["decode"] for q in endpoints}):
        relevant=sorted({q["geom_sha"] for q in endpoints if q["decode"]==which})
        for a,b in combinations(relevant,2):
            k=a+"|"+b
            if k in timings:continue
            began=perf_counter()
            try:
                p=m.fit(objects[a],objects[b])
                q=m.fit(objects[b],objects[a])
                exact=bool(p and q)
                if p!=q:
                    issues.append(dict(target=target,left=a,right=b,reason="one-direction"))
            except (ValueError,RuntimeError,TypeError,IndexError,ArithmeticError) as exc:
                exact=False
                issues.append(dict(target=target,left=a,right=b,reason=repr(exc)))
            timings[k]=[exact,perf_counter()-began]
            evaluations+=1
    return target,timings,issues,evaluations

def source_contract():
    p410=hashes(P410/"SHA256SUMS")
    p116=hashes(P116/"SHA256SUMS")
    core=[
        (P410,r,p410[r]) for r in (CHECKPOINT,MEASURED,"manifests/frozen_system.json",
              "P408_C2_B3_system_factorial/P408_D4_Selection_Results.csv","manifests/historical_bridge_index.sha256",
              "P410_final_thesis_experiments/P410_Fixed_Budget_Results.csv","src/objective_budget.py")]
    core += [(P116,"data/test/"+r,p116["data/test/"+r]) for r in ("generated.json","pools.json",
            "selected_by_target_seed.csv","generation_receipt.json","metric_receipt.json","endpoint_sha256.csv",
            "evaluation/work/alignn/receipt.json","evaluation/work/p0/receipt.json","global_unique_ledger.csv")]
    P406=EX/"P401_P406_ordered_fp64_algorithm_refinement"
    P395=EX/"P387_P395_algorithm_combination_discovery"
    for folder,rel in ((P406,"P406_final_algorithm_and_thesis/P406_Paired_Effects.csv"),
                       (P406,"src/objective_budget_validated.py"),
                       (P395,"P395_GO_STOP_Decision.md"),(P395,"src/compare_combinations.py")):
        core.append((folder,rel,hashes(folder/"SHA256SUMS")[rel]))
    for folder,rel,h in core:
        verify(folder/rel,h)
    lock=read(P410/"manifests/frozen_system.json")
    verify(FROZEN_D4,lock["selection"]["source_sha256"])
    verify(P410/"src/objective_budget.py",lock["reconstruction"]["stage2_driver_sha256"])
    ix=ARCHIVE/"evaluation/work/endpoint_records.json"
    anchor=(P410/"manifests/historical_bridge_index.sha256").read_text().split()[0]
    verify(ix,anchor)
    others=[(FROZEN_D4, lock["selection"]["source_sha256"]),(ix,anchor),
            (EX/"P65_evaluation_reliability_audit/src/p65.py",None)]
    registry=[dict(source=str((folder/rel).relative_to(PROJECT)),sha256=h,source_type="frozen archive seal")
              for folder,rel,h in core]
    for path,h in others:
        from common import sha
        registry.append(dict(source=str(path.relative_to(PROJECT)),sha256=sha(path),source_type="historical verified identity" if h else "source audited"))
    table(M/"historical_source_registry.csv",registry)

def equivalent(pairs, a, b):
    if not a or not b:
        return False
    return a==b or pairs["|".join(sorted((a,b)))][0]

def build(phase, measured=None):
    prereg_hash=hashes(M/"prereg.sha256")["manifests/prereg.md"]
    verify(M/"prereg.md",prereg_hash)
    source_contract()
    partition=split() if not (DIR[411]/"P411_Development_Test_Split.csv").exists() else rows(DIR[411]/"P411_Development_Test_Split.csv")
    if phase!="development":
        config=read(DIR[414]/"P414_Frozen_Algorithm_Config.json")
        assert config["admitted"], "P414 test access requires the sealed development gate"
    wanted={r["target"]:r for r in partition if r["set"]==phase}
    assert len(wanted)==32
    meas_path=Path(measured) if measured else P410/MEASURED
    ledger={(r["record_id"],r["arm"]):r for r in rows(meas_path) if r["target"] in wanted}
    generated={r["record_id"]:r for r in read(ARCHIVE/"generated.json") if r["target_id"] in wanted}
    assert len(generated)==1536
    endpoints={r["record_id"]:r["geometry"] for r in read(ARCHIVE/"evaluation/work/endpoint_records.json") if r["target_id"] in wanted}
    frozen={
        (r["target"],int(r["seed"]),r["decode"]):r for r in rows(ARCHIVE/"selected_by_target_seed.csv")
        if r["selector"]=="D4" and r["target"] in wanted
    }
    index={r["path"]:r["sha256"] for r in rows(ARCHIVE/"endpoint_sha256.csv")}
    timing=read(ARCHIVE/"generation_receipt.json")["timings"]
    rates={(seed,policy):sum(a["sampling_seconds"] for a in timing if a["seed"]==seed and a["decode"]==policy)/
                    sum(a["n"] for a in timing if a["seed"]==seed and a["decode"]==policy)
           for seed in (9301,9302,9303) for policy in ("C0","C2")}
    artifact_records=[]
    pools=[]
    by_target=defaultdict(list)
    seen_cif=set()
    for original in read(ARCHIVE/"pools.json"):
        target=original["target_id"]
        if target not in wanted:continue
        dec=original["policy"]
        ckpt=int(generated[original["rows"][0]["id"]]["training_seed"])
        ref=frozen[target,ckpt,dec]
        public=[]
        outcomes=[]
        for old in original["rows"]:
            rid=old["id"]
            g=generated[rid]
            assert g["policy"]==dec and int(g["training_seed"])==ckpt
            assert g["draw_index"]==len(public)
            admitted=g["readout_status"]=="OK" and g["terminal"]=="EOS_FINISHED" and bool(g["slices"])
            x,fp,t=observe(g["slices"],g["logical_tokens"],admitted)
            available={name:g.get(name) for name in ("logprobs","sequence_logprob","model_log_probability") if name in g}
            public.append(dict(id=rid,draw=g["draw_index"],features=x,graph=fp,feature_seconds=t,eligible=admitted,
                               confidence=next(iter(available.values()),None)))
            paths={}
            for backend,arm in (("D01","A0" if dec=="C0" else "A1"),("B3","A2" if dec=="C0" else "A3")):
                if (rid,arm) not in ledger:continue
                fresh=ledger[rid,arm]
                assert fresh["comparable"]=="True",(rid,arm)
                if old["valid"]:
                    assert fresh["endpoint_sha"]==old["cif_sha"],(rid,arm)
                paths[backend]=dict(wall=float(fresh["wall_s"]),cpu=float(fresh["process_cpu_s"]),
                                    stage2=float(fresh["stage2_s"]),called=bool(fresh["eligible"]=="True"),
                                    physical=int(fresh["physical"]),solver_calls=int(fresh["solver_calls"]),
                                    receipt=fresh["receipt"],status=fresh["status"])
            assert "D01" in paths and (dec=="C0" or "B3" in paths),(rid,ledger.keys())
            endpoint=endpoints[rid]
            if old["valid"]:
                cif=Path(old["cif"])
                header=str(cif.relative_to(P116))
                if header not in seen_cif:
                    verify(cif,index[header])
                    seen_cif.add(header)
                assert endpoint["cif_sha256"]==old["cif_sha"]==index[header]
                assert endpoint["structure_sha256"]==old["geom_sha"]
                by_target[target].append(dict(geom_sha=old["geom_sha"],decode=dec,structure_json=endpoint["structure_json"]))
            outcome={k:old[k] for k in ("valid","score","P0_error","eform_hit","gap_hit","joint","fingerprint",
                         "e3","geom_sha","eform","gap","cif","cif_sha","geometry_status")}
            outcome.update(cost=paths,structure_json=endpoint.get("structure_json"))
            outcomes.append(outcome)
            artifact_records.append(dict(target=target,checkpoint=ckpt,decoder=dec,request_id=g["request_id"],
                 record_id=rid,draw=g["draw_index"],raw_slices=g["slices"],atoms=x[0],periodic_edges=x[1],
                 token_count=g["logical_tokens"],model_log_probability=public[-1]["confidence"],
                 reconstruction_seed=g["reconstruction_seed"],prompt_sha256=g["prompt_sha256"],
                 rng_tape=g["tape_sha256"],**outcome))
        pools.append(dict(target=target,checkpoint=ckpt,decode=dec,category=wanted[target]["category"],
                        sampling_seed=original["seed"],target_eform=float(wanted[target]["condition"]),candidates=public,outcomes=outcomes,
                        distance=original["distance"],angle_distance=original["angle_distance"],
                        archived_selected=__import__("json").loads(ref["selected_ids"]),
                        archived_geometry=float(ref["geometry"]), archived_unique=int(ref["e3_unique"]),
                        archived_generation_s=8*rates[ckpt,dec], selector_s=float(ref["seconds"])))
    assert len(pools)==192 and len(artifact_records)==1536
    for p in pools:
        a=p["archived_selected"]
        for r in artifact_records:
            if r["target"]==p["target"] and r["checkpoint"]==p["checkpoint"] and r["decoder"]==p["decode"]:
                r["D4_selected"]=r["record_id"] in a
    start=perf_counter()
    saved=R/(phase+"_matches.json")
    if saved.exists():
        bundle=read(saved)
        per_group=bundle["pairs"]
        problems=bundle["issues"]
        n=bundle["compared"]
    else:
        per_group={}
        problems=[]
        n=0
        with ProcessPoolExecutor(max_workers=8) as executor:
            for target,pairs,errors,used in executor.map(match_target, sorted(by_target.items())):
                per_group[target]=pairs
                problems.extend(errors)
                n+=used
        save(saved,dict(pairs=per_group,issues=problems,compared=n,wall_s=perf_counter()-start))
    for p in pools:
        common=per_group.get(p["target"],{})
        p["pair_known"]=[[tuple(
            common.get("|".join(sorted((a["geom_sha"],b["geom_sha"]))),[a["geom_sha"]==b["geom_sha"],0.])
            if a["valid"] and b["valid"] else (False,0.))
                        for b in p["outcomes"]] for a in p["outcomes"]]
    save(R/(phase+"_pools.json"),pools)
    table(DIR[411] / ("P411_Candidate_Pool_Manifest.csv" if phase=="development" else "P414_private_candidates.csv"),artifact_records)
    table(M/(phase+"_matcher_issues.csv"),problems or [dict(status="NO_MATCHER_EXCEPTIONS")])
    if phase=="development":
        table(DIR[413]/"P413_PreReconstruction_Feature_Registry.csv",
              [dict(feature=name,observed_when="after generation, before P96",source="SLICES token features")
               for name in NAMES]+
              [dict(feature="normalized_graph_counter",observed_when="after generation, before P96",source="element pair, degree and periodic translation histogram"),
               dict(feature="likelihood",observed_when="absent",source="archived rows have token IDs and request timing, no sequence probability")])
    print("Audited",phase,len(pools),"pools",len(artifact_records),"requests, pair eval",n,"matcher warnings",len(problems),flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=("development","policy_holdout"))
    parser.add_argument("--measured")
    a=parser.parse_args()
    build(a.phase,a.measured)
