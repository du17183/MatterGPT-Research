"""Read original certified outputs and construct outcome-blind grouped partitions."""
import csv
import gzip
import json
from collections import Counter, defaultdict
from math import gcd
from pathlib import Path
import numpy as np
from paths206 import D, P200, P195, REPORT
from data189 import dump, sha, stable, write_csv
from stats200 import lines, composition_key

SPLITS=("Train","Validation","Test_composition","Test_target","Test_both")
POLICY="P200 canonical T_M AR@3000/C2/temp1/P96-90s/ALIGNN legacy"


def check_sources():
    accepted=tuple(dict.fromkeys(("data/targets.json","src/compose200.py","src/eval200.py",
        "P205_final_decision/P205_GO_STOP_Decision.md",
        "P205_final_decision/P205_Source_of_Gain_Analysis.md","P205_final_decision/P205_Property_Response_Analysis.md",
        "P205_final_decision/P205_P197_Reproduction.md","data/frozen_parent.json")+tuple(
        f"data/p200_factorial/{v}" for v in ("raw.jsonl","proposals.jsonl","pools.json","evaluation/work/endpoint_records.json",
        "evaluation/work/p0/predictions.jsonl","evaluation/work/alignn/predictions.jsonl"))))
    idx={p.removeprefix("./"):h for h,p in (ln.split(maxsplit=1) for ln in (P200/"SHA256SUMS").read_text().splitlines())}
    evidence={}
    for r in accepted:
        h=sha(P200/r)
        assert h==idx[r],r
        evidence[str(P200/r)]=h
    parent=json.loads((P200/"data/frozen_parent.json").read_text())
    for k in ("data/training/AR/step3000.pt","data/training/composition/step6000.pt"):
        assert sha(P195/k)==parent[k]
        evidence[str(P195/k)]=parent[k]
    dump(D/"source_identity.json",evidence)


def chemistry(a):
    return json.dumps(composition_key(a,reduced=True),separators=(",",":"))


def y_for(q):
    return [q["condition"]["formation_energy_per_atom"],q["reference_gap"]]


def metadata(folder,arms=None):
    e=json.loads((folder/"evaluation/work/endpoint_records.json").read_text())
    p=json.loads((folder/"pools.json").read_text())
    judge={x["id"]:x for q in p for x in q["rows"]}
    clock={}
    for kind in ("alignn","p0"):
        path=folder/f"evaluation/work/{kind}/predictions.jsonl"
        clock[kind]={r["structure_sha256"]:r["eval_wall_s"] for r in lines(path)}
    bank={f'{r["target_id"]}:{r["policy"]}:{r["draw_index"]}':r for r in lines(folder/"proposals.jsonl")}
    records=[]
    for q in e:
        if arms and q["arm"] not in arms: continue
        r=judge[q["row_id"]]; g=q["geometry"]
        link=q["composition_packet_id"]
        prop=bank.get(link)
        a=q["atom_symbols"]
        assert a and q["known_atoms"] is None
        assert q["target_system"]=="UNKNOWN"
        assert q["checkpoint_sha"]==sha_cached()
        assert q["status"]=="ACCEPTED" or not r["valid"]
        y=y_for(q)
        ep,bp=r["eform"],r["gap"]
        rr=bool(r["valid"])
        assert rr or (ep is None and bp is None)
        hit=bool(rr and ep is not None and bp is not None and abs(ep-y[0])<=.35 and abs(bp-y[1])<=.50)
        assert hit==r["joint"]
        t_geo=g["wall_s"]
        eval_cost=sum(x.get(g["structure_sha256"],0) for x in clock.values())
        records.append(dict(request_id=q["row_id"],target_id=q["comp_group"],target_E=y[0],target_B=y[1],
            atoms=a,composition=chemistry(a),atom_count=len(a),absolute_counts=dict(Counter(a)),source=prop["policy"] if prop else q.get("proposal_source"),
            proposal_id=link,ordered_composition_logprob=(prop or q).get("ordered_composition_logprob"),
            protocol=POLICY,topology_checkpoint_sha=q["checkpoint_sha"],composition_checkpoint_sha=q["composition_checkpoint_sha"],
            source_dataset=folder.name,group=q.get("dataset_group",""),supplement_split=q.get("dataset_partition",""),
            target_support=q["support"],graph_valid=bool(q["native_pass"] and q["c2_pass"]),CIF_reconstructed=bool(g["parsed"]),
            R=rr,E=ep,B=bp,J=hit,CIF=r["cif"],CIF_SHA256=r["cif_sha"],
            local_structure_class=f"{q['target_id']}:{r['e3']}" if r["e3"] is not None else None,
            frozen_geometry_status=g["status"],sample_seed=q["sampling_seed"],reconstruction_seed=q["reconstruction_seed"],
            graph_generation_s=q["generation_share_s"],comp_s=q["composition_share_s"],geometry_worker_s=t_geo,
            proxy_worker_s=eval_cost,downstream_worker_cost_s=q["generation_share_s"]+t_geo+eval_cost,
            physical_topology_forward_count=q["forward_calls"],arm=q["arm"]))
    assert len(records)==len({q["request_id"] for q in records})
    return records


from functools import lru_cache
@lru_cache(maxsize=1)
def sha_cached():
    return sha(P195/"data/training/AR/step3000.pt")


def split_history(data):
    targets=sorted({r["target_id"] for r in data},key=lambda t:stable("P206 target lock",t))
    assert len(targets)==32
    ta,tv,tt=set(targets[:20]),set(targets[20:24]),set(targets[24:])
    tag=lambda s: int(stable("P206 composition lock",s)[:12],16)%10
    seen={q["composition"] for q in data if q["target_id"] in ta and tag(q["composition"])>=4}
    val_comp={q["composition"] for q in data if q["target_id"] in tv and tag(q["composition"])>=4}
    for r in data:
        t,c=r["target_id"],r["composition"]
        k=tag(c)
        s="Reserve"
        if t in ta and c in seen: s="Train"
        elif t in ta and k<=1: s="Test_composition"
        elif t in tv and k>=4: s="Validation"
        elif t in tt and c in seen: s="Test_target"
        elif t in tt and k>=2 and c not in val_comp: s="Test_both"
        r["split"]=s
    return data,targets


def supplement_plan(data,targets):
    rng=lambda phrase,x:stable("P206 supplement v1",phrase,x["request_id"])
    groups=[]
    used=set()
    def add(r,split,yrow=None):
        y=r if yrow is None else yrow
        k=(r["composition"],y["target_id"])
        if k in used: return False
        used.add(k)
        groups.append(dict(group=f"Q{len(groups):03}",split=split,atoms=r["atoms"],proposal_source=r["source"],
            composition_checkpoint_sha=r["composition_checkpoint_sha"],ordered_composition_logprob=r["ordered_composition_logprob"] if yrow is None else None,
            proposal_original_E=r["target_E"],proposal_original_B=r["target_B"],
            probability_is_for_current_target=yrow is None,proposal_id=r["proposal_id"],historical_request=r["request_id"],
            target_id=y["target_id"],e=y["target_E"],b=y["target_B"],support=y["target_support"],draws=8))
        return True
    # This logic uses only composition, requested targets and IDs. No R/E/B/J.
    for spl,n in (("Train",24),("Validation",8),("Test_composition",8),("Test_both",8)):
        rs=[r for r in data if r["split"]==spl]
        order=sorted(rs,key=lambda r:rng(spl,r))
        distinct=set()
        for q in order:
            if len(distinct) >= n: break
            if q["target_id"] not in distinct and add(q,spl):
                distinct.add(q["target_id"])
        already=sum(x["split"]==spl for x in groups)
        if already>n:
            # All target panels have at most n target identities by construction.
            raise AssertionError((spl,already,n))
        for r in order:
            if sum(x["split"]==spl for x in groups)>=n: break
            add(r,spl)
        assert sum(x["split"]==spl for x in groups)==n
    source=[r for r in data if r["split"]=="Train"]
    ys={r["target_id"]:r for r in data}
    for targ in targets[-8:]:
        y=ys[targ]
        ranked=sorted(source,key=lambda q:((q["target_E"]-y["target_E"])**2+((q["target_B"]-y["target_B"])/1.4)**2,rng("nearest",q)))
        assert any(add(r,"Test_target",y) for r in ranked[:64])
    for j,targ in enumerate(targets[:8]):
        y=ys[targ]
        # Alternate nearest and nonlocal train proposal sources for error coverage.
        ranked=sorted([q for q in source if q["target_id"]!=targ],key=lambda q:((q["target_E"]-y["target_E"])**2+((q["target_B"]-y["target_B"])/1.4)**2,rng("range",q)),
                      reverse=bool(j%2))
        assert any(add(r,"Train",y) for r in ranked[:64])
    assert len(groups)==64
    return groups


def report(data,file):
    counts={}
    for s in (*SPLITS,"Reserve"):
        x=[q for q in data if q["split"]==s]
        g=Counter((q["target_id"],q["composition"]) for q in x)
        measured=[q for q in x if q["E"] is not None and q["B"] is not None]
        win=[q for q in x if q["J"]]
        counts[s]=dict(requests=len(x),targets=len({q["target_id"] for q in x}),comp=len({q["composition"] for q in x}),
            combinations=len(g),min_repeats=min(g.values(),default=0),max_repeats=max(g.values(),default=0),
            reasonable=sum(q["R"] for q in x),measured=len(measured),joint=len(win),
            negative_gap=sum(q["B"]<0 for q in measured),zero_gap=sum(q["B"]==0 for q in measured),
            repeated_groups=sum(n>=2 for n in g.values()))
    tr=[q for q in data if q["split"]=="Train"]
    va=[q for q in data if q["split"]=="Validation"]
    t={q["target_id"] for q in tr}; v={q["target_id"] for q in va}
    C={q["composition"] for q in tr}; V={q["composition"] for q in va}
    assert not t&v
    for r in data:
        s=r["split"];c=r["composition"];y=r["target_id"]
        if s=="Test_composition": assert c not in C|V and y in t
        if s=="Test_target": assert c in C and y not in t|v
        if s=="Test_both": assert c not in C|V and y not in t|v
    assert not ({r["composition"] for r in data if r["split"]=="Test_composition"}&
                {r["composition"] for r in data if r["split"]=="Test_both"})
    dump(file,counts)


def main(mode):
    fname={"history":"history_dataset.json","union":"union_dataset.json"}[mode]
    if mode=="history":
        check_sources()
        data,targets=split_history(metadata(P200/"data/p200_factorial",{"X00","X10"}))
        assert len(data)==512
        plan=supplement_plan(data,targets)
        dump(D/"supplement_plan.json",plan)
        dump(D/"supplement_plan_receipt.json",dict(groups=len(plan),requests=len(plan)*8,sha=sha(D/"supplement_plan.json"),
             counts=dict(Counter(r["split"] for r in plan)),fixed_cpu_workers=24,max_jobs=512,per_job_seconds=90,gpu_budget_h=.35))
    else:
        data=json.loads((D/"history_dataset.json").read_text())
        ext=metadata(D/"p206_supplement")
        assert len(ext)==512
        for q in ext:
            assert q["supplement_split"] in SPLITS
            q["split"]=q["supplement_split"]
        data+=ext
    assert len(data)==len({q["request_id"] for q in data})
    report(data,D/f"{mode}_coverage.json")
    dump(D/fname,data)
    if mode=="union":
        write_csv(REPORT/"P210_Dataset_Manifest.csv",[r|dict(atoms=json.dumps(r["atoms"]),absolute_counts=json.dumps(r["absolute_counts"]))
                  for r in data])
    print(mode,len(data),dict(Counter(r["split"] for r in data)),flush=True)


if __name__=="__main__":
    import sys
    main(sys.argv[1])
