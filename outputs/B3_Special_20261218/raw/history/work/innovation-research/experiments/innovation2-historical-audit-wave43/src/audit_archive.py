"""Read-only cross-check of the recovered W43 evidence. Never calls a solver."""
from collections import Counter
import csv
from hashlib import sha256
from pathlib import Path
import os
import gzip
import json
import re

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=Path(os.environ.get("W43_RESULTS",ROOT/"raw"))
EXPERIMENTS=ROOT.parent
RESEARCH=EXPERIMENTS.parent
ARCHIVE=RESEARCH/"archive/project/experiments"
REF=ROOT.parents[3]/"slices-inverse-generation"
DATA=REF/"recovery_assets/restored/experiments"
PHASE=next(DATA.glob("P401_P406_*"))
DIGEST_FIELDS=("trace_sha","grad_trace_sha","point_trace_sha","x_end_sha","task","nit","f_end",
               "target_sha","bounds_sha","physical_scalar_evaluations")
ARMS=("serial","numpy","unordered","original","ordered","m512")


def dump(name,data):
    (OUTPUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n")


def sha(payload):
    return sha256(payload).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def match(a,b,fields):
    if not a or not b:
        return None
    return len(a)==len(b) and all(all(x.get(k)==y.get(k) for k in fields)
                                  for x,y in zip(a,b))


def timing(base,test,idx):
    a=np.asarray(base)
    b=np.asarray(test)
    d=1-b[idx].sum(1)/a[idx].sum(1)
    median=np.median(1-b[a>0]/a[a>0])  # Stage 2 can be absent for a family
    return dict(baseline_sum=float(a.sum()),candidate_sum=float(b.sum()),
                reduction=float(1-b.sum()/a.sum()),individual_median_reduction=float(median),
                baseline_p50=float(np.median(a)),candidate_p50=float(np.median(b)),
                baseline_p95=float(np.quantile(a,.95)),candidate_p95=float(np.quantile(b,.95)),
                ci=np.quantile(d,[.025,.975]).tolist())


def cif(folder,record):
    paths=list((folder/"structures").glob("*.cif"))
    if record["cif_sha"] is None:
        assert not paths
        return None
    assert len(paths)==1
    content=paths[0].read_bytes()
    assert sha(content)==record["cif_sha"]
    return content


def paired():
    independent=read(PHASE/"manifests/independent.json")
    development=read(PHASE/"manifests/development.json")
    formula=lambda xs:{x["composition"] for x in xs}
    assert len(independent)==len(formula(independent))==58
    assert len(development)==len(formula(development))==24
    assert not formula(independent)&formula(development)
    assert len({x["raw_sha"] for x in independent})==58
    idx=np.random.default_rng(401406).integers(0,58,(20000,58))
    rows=[]
    summaries={}
    for protocol in ("native","hard"):
        vals={arm:[] for arm in ARMS}
        for t in independent:
            inputs={}
            for arm in ARMS:
                folder=PHASE/"raw"/f"p405_{protocol}"/sha(t["id"].encode())/f"{protocol}_{arm}"
                rec=read(folder/"receipt.json")
                assert rec["case"]==t["id"] and rec["arm"]==f"{protocol}_{arm}"
                assert rec["result"]["input_sha256"]==sha(t["raw"].encode())==t["raw_sha"]
                inputs[arm]=rec,cif(folder,rec)
            baseline,base_cif=inputs["serial"]
            for arm,(x,blob) in inputs.items():
                a=baseline["optimizer"]
                b=x["optimizer"]
                assert x["status"]==baseline["status"] and bool(a)==bool(b)
                assert x["result"]["graph_cert_sha256"]==baseline["result"]["graph_cert_sha256"]
                if protocol=="hard":
                    assert all(s["physical_budget"]==15000 and s["physical_scalar_evaluations"]<=15000 for s in b)
                row=dict(protocol=protocol,case=t["id"],arm=arm,status=x["status"],wall=x["wall_s"],cpu=x["cpu_s"],
                         solver_stage_count=len(b),trace_equal=match(a,b,DIGEST_FIELDS),
                         physical_evals=sum(k["physical_scalar_evaluations"] for k in b),
                         objective_digest_equal=match(a,b,("objectives_sha",)),
                         cif_equal=base_cif==blob if blob is not None else None,has_cif=blob is not None,
                         stage2_seconds=sum(s["stage2_wall_s"] for s in b),hard_budget_stops=sum(s["rejected_complete_fg"] for s in b))
                rows.append(row)
                vals[arm].append(row)
        comparisons={}
        for arm,v in vals.items():
            head=[r["wall"] for r in vals["serial"]]
            tail=[r["wall"] for r in v]
            comparisons[arm]=dict(timing=timing(head,tail,idx),
                 status=dict(Counter(r["status"] for r in v)),solver_inputs=sum(r["solver_stage_count"]>0 for r in v),
                 trace_exact=sum(r["trace_equal"] is True for r in v),
                 objective_digest_exact=sum(r["objective_digest_equal"] is True for r in v),
                 cif_exact=sum(r["cif_equal"] is True for r in v),cif_written=sum(r["has_cif"] for r in v),
                 physical_evals=sum(r["physical_evals"] for r in v),
                 stage2_seconds=sum(r["stage2_seconds"] for r in v),
                 hard_denials=sum(r["hard_budget_stops"] for r in v))
        original=vals["original"]
        numpy=vals["numpy"]
        comparisons["original_vs_numpy"]=timing([r["wall"] for r in numpy],[r["wall"] for r in original],idx)
        summaries[protocol]=comparisons
    with (OUTPUT/"p406-all-arms.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    dump("p406-full-audit.json",dict(heldout=58,development=24,composition_overlap=0,
                                   requests=len(rows),bootstrap_pairs=20000,by_protocol=summaries))


def mechanism():
    outcomes={}
    for d in sorted((PHASE/"raw/p403_witness").glob("*/*")):
        if not (d/"receipt.json").is_file():
            continue
        r=read(d/"receipt.json")
        measured=[]
        for n,o in enumerate(r["optimizer"]):
            with gzip.open(d/f"trace_{n}.json.gz","rt") as f:
                budget=json.load(f)["budget"]
            cnt=Counter()
            reserved=0
            in_flight=0
            for x in budget:
                ev=x["event"]
                k=x["n"]
                if ev=="reserved":
                    assert reserved==in_flight==0
                    reserved=k
                    if o["physical_budget"] is not None:
                        assert cnt["physical"]+reserved<=o["physical_budget"]
                elif ev=="dispatch":
                    assert in_flight==0 and reserved>=k
                    in_flight=k
                    reserved-=k
                    cnt["physical"]+=k
                elif ev=="completed":
                    assert in_flight==k
                    in_flight=0
                elif ev=="scalar":
                    cnt["physical"]+=k
                elif ev in ("released","commit"):
                    assert not in_flight and k==reserved and (ev!="commit" or not k)
                    reserved=0
                elif ev=="denied":
                    assert o["physical_budget"] is not None and cnt["physical"]+k>o["physical_budget"]
                    cnt["denied"]+=1
            assert in_flight==reserved==0
            assert cnt["physical"]==o["physical_scalar_evaluations"] and cnt["denied"]==o["rejected_complete_fg"]
            measured.append(dict(dimension=o["solver_dimension"],physical=cnt["physical"],cap=o["physical_budget"],
                                 task=o["task"],denied=cnt["denied"],optimizer_nfev=o["optimizer_nfev"],
                                 trace_events=len(budget)))
        outcomes[d.name]=measured
    assert len(outcomes)==10
    controls=Counter()
    for f in sorted((PHASE/"raw/p402_micro_corrected").glob("*/native_micro/micro_*.json")):
        for t in read(f)["tests"]:
            controls["total"]+=1
            if t["policy"] in ("ordered","original"):
                controls["ordered"]+=1
                controls["objectives_exact"]+=bool(t["objective"]["exact"])
                controls["gradients_exact"]+=bool(t["gradient"]["exact"])
    assert controls==dict(total=572,ordered=506,objectives_exact=506,gradients_exact=506)
    dump("p402-p403-mechanism.json",dict(local_scenarios=controls,budget_witness=outcomes))


def index():
    """Scan decision-bearing artifacts across all enumerated archival groups."""
    catalogs={}
    waves={f"W{i:02}":EXPERIMENTS/f"innovation2-cross-wave{i}" for i in range(1,41)}
    waves.update(W41=EXPERIMENTS/"innovation2-graph-edit-wave41",W42=EXPERIMENTS/"innovation2-pretrained-edit-wave42")
    groups={"P":sorted(x for x in ARCHIVE.glob("P*") if x.is_dir()),
            "Q":sorted(EXPERIMENTS.glob("innovation2-q*")),"W":list(waves.values()),
            "other":sorted(x for x in EXPERIMENTS.iterdir() if x.is_dir() and not x.name.startswith("innovation2-cross-wave")
                           and x not in waves.values() and not x.name.startswith("innovation2-q") and x!=ROOT)}
    for label,folders in groups.items():
        catalog={}
        for root in folders:
            docs=set(root.glob("*.md"))|set(root.glob("reports/*.md"))|set(root.glob("P*/*.md"))|set(root.glob("P*/reports/*.md"))
            hits={}
            for path in sorted(docs):
                if not re.search(r"decision|recommendation|GO_STOP|summary|证据|thesis|baseline|evidence|README|^First_Departure$|^Q01_Oracle$",path.stem,re.I):
                    continue
                content=path.read_bytes()
                lines=content.decode("utf-8",errors="replace").splitlines()
                decisions=[x.strip()[:240] for x in lines if re.search(r"STOP|\bGO\b|PASS|HOLD|FAIL|RETAIN|裁决|冻结",x,re.I)]
                hits[str(path.relative_to(RESEARCH))]=dict(sha256=sha(content),headline=decisions[:3])
            catalog[root.name]=dict(markdown_considered=len(docs),decision_and_evidence=hits)
        catalogs[label]=catalog
    assert len(catalogs["W"])==42 and all(x["markdown_considered"] for x in catalogs["W"].values())
    dump("history-index.json",catalogs)
    dump("history-coverage.json",{k:dict(directories=len(v),markdown_considered=sum(x["markdown_considered"] for x in v.values()),
          decisions_and_evidence_indexed=sum(len(x["decision_and_evidence"]) for x in v.values())) for k,v in catalogs.items()})


if __name__=="__main__":
    paired()
    mechanism()
    index()
    print("P406 receipt audit, P402 arithmetic and P403 journal replay, and historical catalog finished.")
