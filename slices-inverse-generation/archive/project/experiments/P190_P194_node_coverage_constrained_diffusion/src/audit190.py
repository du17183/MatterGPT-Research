"""Join frozen genotypes and endpoint receipts, check node coverage and competing failures."""
from pathlib import Path
import csv
from collections import Counter, defaultdict
import json

from codec184 import OLD as P179, sha, dump, write_csv, read_rows

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT.parent
P184 = next(EXP.glob("P180_P184_*"))
P189 = next(EXP.glob("P185_P189_*"))
VIEW184 = P184 / "P184_independent_generation"
VIEW189 = P189 / "P189_independent_validation"
DATA = ROOT / "data"
A = ROOT / "P190_failure_attribution"
ARMS = {
    "B0": ("B1", P184, VIEW184),
    "B1": ("B1_historical", P189, VIEW189),
    "B2": ("M0", P189, VIEW189),
    "B3": ("C1", P189, VIEW189),
    "B4": ("C2_random", P189, VIEW189),
    "B5": ("C3_periodic", P189, VIEW189),
}


def csv_rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def json_rows(path):
    with path.open() as stream:
        return list(map(json.loads, stream))


def sorted_edges(values):
    return tuple((int(u), int(v), tuple(t)) for u, v, t in values)


def node_cover(graph, n, reject_zero_loop=False):
    """Incident edge count. A self-edge touches its single index once."""
    covered = [0] * n
    for u, v, t in graph:
        if not (0 <= u < n and 0 <= v < n):
            continue
        if reject_zero_loop and u == v and not any(t):
            continue
        covered[u] += 1
        if u != v:
            covered[v] += 1
    return covered


def flags(g, n):
    assert n > 0
    from gain179 import forest_form, signed_records, subgroup
    endpoints_ok = all(0 <= u < n and 0 <= v < n for u, v, _ in g)
    gains_ok = all(len(t) == 3 and all(type(k) is int and -1 <= k <= 1 for k in t) for _, _, t in g)
    if not endpoints_ok or not gains_ok:
        raise ValueError("frozen source outside its registered support")
    signed = signed_records(g)
    covered = node_cover(signed, n)
    sanitized = node_cover(signed, n, reject_zero_loop=True)
    _, comp, winds = forest_form(n, signed)
    snf = subgroup(tuple(t for ws in winds.values() for t in ws))[1]
    loops = {(u,t) for u,v,t in signed if u==v}
    axes = [{j for j, (_,_,t) in enumerate(signed) if t[k]!=0} for k in range(3)]
    a,b,c = axes
    axis_strict = bool((b-a if len(b)>=len(a) else a-b) and ((a|b)-c if len(a)+len(b)>=len(c) else c-(a|b)))
    return dict(nodes=n,edges=len(g),uncovered=[i for i,v in enumerate(covered) if v==0],
                uncovered_without_zero_self=[i for i,v in enumerate(sanitized) if v==0],
                exact_duplicate=len(signed)!=len(g),reverse_record_found=any(u>v for u,v,_ in g),
                zero_self=sum(not any(t) for _,t in loops),
                self_antipodes=sum(any(t) and (u,tuple(-x for x in t)) in loops for u,t in loops)//2,
                quotient_components=len(set(comp)),homology_cycle_count=len(signed)-n+len(set(comp)),
                voltage_rank=len(snf),subgroup_snf=list(snf),axis_support=[len(z) for z in axes],strict_axis_support=axis_strict,
                native_edge_count=len(signed),mean_incidence=sum(covered)/n,
                multi_pairs=sum(m>1 for m in Counter((u,v) for u,v,_ in signed).values()))


def model_id(arm, trained, home):
    if arm in ("B0","B1"):
        source=P184/"P183_gpu_training/B1_18001_gpu_step2000.pt"
        meta=json.loads((P184/"P183_gpu_training/B1_18001_gpu_config.json").read_text())
        step=2000
        exp=64000
        ckind="checkpoint selected in P184, reused directly"
        lr=meta["lr"]
    else:
        rev=home/"data"/"training"/f"{trained}_18501"
        source=rev/"step24000.pt"
        meta=json.loads((rev/"config.json").read_text())
        exp=24000*meta["batch"]
        step=24000
        ckind="24,000 fixed update checkpoint, reverse steps selected on Validation"
        lr=meta["lr"]
    expected_lines=(home/"SHA256SUMS").read_text().splitlines()
    master=P184 if arm in ("B0","B1") else home
    if master != home:
        expected_lines=(master/"SHA256SUMS").read_text().splitlines()
    local=str(source.relative_to(master))
    expected=next(line.split()[0] for line in expected_lines if line.split(maxsplit=1)[1].strip()==local)
    obtained=sha(source)
    assert expected==obtained, source
    kind={"B0":"iid event slot","B1":"iid event slot","B2":"iid event slot","B3":"iid binary channels",
          "B4":"random 27-channel grouping", "B5":"same endpoint 27-channel grouping"}[arm]
    return dict(checkpoint_path=str(source), checkpoint_sha=obtained, n_params=meta["params"],
                training_checkpoint_updates=step, exposures_this_stage=exp, lr=lr, noise=kind,
                initial_checkpoint="P184 step6000" if arm not in ("B0","B1") else "P184 scratch",
                original_optimizer="reset" if arm not in ("B0","B1") else "AdamW training",
                reverse="absorbing + factorized event + max8 duplicate proposals" if arm in ("B0","B1","B2")
                else "absorbing + independent Bernoulli by channel",
                t_forward="[0.04,1)", selection=ckind)


def main():
    registry=[]
    fails=[]
    arms=[]
    selected=[]
    for b,(name, home, view) in ARMS.items():
        pnum=184 if b=="B0" else 189
        ep_path=home/f"P{pnum}_CIF_Reconstruction_Results.csv"
        end={r["request"]:r for r in csv_rows(ep_path) if r["arm"]==name}
        graph_path=view/f"{name}_raw.jsonl"
        raw=json_rows(graph_path)
        assert len(raw)==len(end)==512 and {r["request"] for r in raw}==set(end)
        target_path=(view/"P184_Discovery_Targets.csv" if pnum==184 else home/"data/panel_manifest.csv")
        targets={r["id"]:r for r in csv_rows(target_path) if pnum==184 or r["phase"]=="Discovery"}
        # Old P184 raw failures can lack atom_labels. Its frozen discovery manifest carries exact labels.
        meta=model_id(b,name,home)
        assert {r["checkpoint"] for r in raw}=={meta["checkpoint_sha"]}
        assert len({r["step_count"] for r in raw})==1
        subset=[]
        for j,r in enumerate(raw):
            y=end[r["request"]]
            good=y["reasonable_CIF"]=="True"
            early=r["status"]
            atoms=r.get("atom_labels") or targets[r["target_id"]]["elements"].split()
            assert atoms and r["target_id"]==y.get("target", y.get("target_id"))
            g=sorted_edges(r["graph"])
            f=flags(g,len(atoms))
            partial=early=="EVENT_PROPOSALS_EXHAUSTED"
            coverage=bool(f["uncovered"]) and not partial
            stage="PASS"
            label=[]
            if coverage:
                label+=["F01","F02"]
            if f["exact_duplicate"]:
                label.append("F05")
            if f["reverse_record_found"]:
                label.append("F06")
            if y.get("composition_at_valid",y.get("composition_correct_CIF"))=="False" and y["status"]=="UNIQUE_CIF":
                label.append("F07")
            if early=="EMPTY_GRAPH":
                label.append("F08")
            if not partial:
                if f["quotient_components"]>1:
                    label.append("F09_DIAGNOSTIC")
                if f["voltage_rank"]<3 or f["subgroup_snf"]!=[1,1,1] or f["homology_cycle_count"]<3:
                    label.append("F10_DIAGNOSTIC")
                if not r["C2"]:
                    label.append("F11")
                if not r["native"]:
                    label.append("F12")
            if early=="ACCEPTED" and not good:
                label.append("F14" if y["status"]=="GEOMETRY_REJECTED" else "F13")
            if partial:
                label.append("F15")
                stage="Event proposal exhaustion (partial representation)"
            elif early=="EMPTY_GRAPH":
                stage="Empty graph / serialization"
            elif coverage:
                stage="Node coverage necessary for C2; native may fail earlier on cycle count"
            elif not r["C2"] and not r["native"]:
                stage="C2 and native readout"
            elif not r["C2"]:
                stage="C2 readout"
            elif not r["native"]:
                stage="Native readout"
            elif early=="ACCEPTED" and not good:
                stage="Geometry validity" if y["status"]=="GEOMETRY_REJECTED" else "P96 reconstruction"
            # Native checker order is known; opaque lattice/cocycle exception stays explicit.
            native_cause=None
            if not partial and r["serialized"] and not r["native"]:
                if f["homology_cycle_count"]<3:
                    native_cause="H1 cycle count <3"
                elif f["uncovered"]:
                    native_cause="Uncovered node"
                elif not all(f["axis_support"]):
                    native_cause="At least one lattice axis absent"
                elif not f["strict_axis_support"]:
                    native_cause="Strict axis sets"
                else:
                    native_cause="Lattice/cocycle or other uninstrumented native check"
            record=dict(baseline=b,source_arm=name,request=r["request"],target=r["target_id"],n_atoms=len(atoms),
                         composition=r["composition"] if "composition" in r else targets[r["target_id"]]["composition"],
                         reasonable=good,unique=y.get("unique",y.get("E3_unique"))=="True",
                         CIF=y["cif"],CIF_sha=y["cif_sha256"],
                         C2=r["C2"],native=r["native"],serialized=r["serialized"],sampling_status=early,
                         P96_status=y["status"],raw_row=j,raw_path=str(graph_path),endpoint_table=str(ep_path),
                         P96_receipt=y.get("source_path",y.get("geometry_receipt","")),partial=partial,
                         covers_failure=not good and coverage,
                         coverage_necessary_for_c2=coverage and not r["C2"],
                         native_rejection_precedence=native_cause, failure_codes=" ".join(label),first_stage=stage,
                         score_steps=r["step_count"], model_seconds=r["model_batch_s"]/8,
                         readout_s=r["readout_s"],duplicate_rejections=r["reject_dup"],
                         proposals=r["proposals"],event_slots_frozen=n_known(r), **f)
            registry.append(record)
            subset.append(record)
            if not good:
                fails.append(record)
            if b in ("B3","B4") and record["covers_failure"]:
                selected.append(dict(r, baseline=b, graph=record_g(g), uncovered=f["uncovered"],old_rank=f["voltage_rank"]))
        assert sum(r["reasonable"] for r in subset)==dict(B0=455,B1=484,B2=422,B3=493,B4=481,B5=487)[b]
        coverage=[r for r in subset if r["covers_failure"]]
        n_success=sum(r["reasonable"] for r in subset)
        C=sum(r["unique"] for r in subset)
        arms.append(dict(baseline=b,source_arm=name,requests=len(subset),reasonable=n_success,unique=C,
                    F=len(subset)-n_success, F_cover=len(coverage),F_cover_pct=len(coverage)/len(subset),
                    F_all_pct=(len(subset)-n_success)/len(subset),repeat_exhausted=sum(r["partial"] for r in subset),
                    F_cover_targets=len({r["target"] for r in coverage}),
                    partial_with_uncovered=sum(r["partial"] and bool(r["uncovered"]) for r in subset),
                    F_cover_native_also_rankfirst=sum(r["native_rejection_precedence"]=="H1 cycle count <3" for r in coverage),
                    F_cover_n_hist=json.dumps(dict(sorted(Counter(len(r["uncovered"]) for r in coverage).items()))),
                    reverse_steps=next(iter(subset))["score_steps"], **meta))
    write_csv(A/"P190_Failure_Registry.csv",fails)
    write_csv(A/"P190_Current_Coverage_Failure_Analysis.csv",arms)
    write_csv(DATA/"P190_All_Request_Join.csv",registry)
    dump(DATA/"P190_Oracle_Eligible.json",selected)
    print("counts", [(x["baseline"],x["F"],x["F_cover"],x["partial_with_uncovered"]) for x in arms],flush=True)


def n_known(r):
    events=r.get("slot_events")
    return sum(x[0]!=-2 for x in events) if events is not None else ""


def record_g(edges):
    return [[u,v,list(t)] for u,v,t in edges]

if __name__=="__main__":
    main()
