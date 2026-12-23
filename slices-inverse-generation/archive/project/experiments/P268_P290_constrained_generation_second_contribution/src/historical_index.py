"""Record concrete prior conclusions joined to their code and available result tables."""
from pathlib import Path
from hashlib import sha256
import csv
import json

ROOT=Path.cwd()
E=ROOT.parent
A=ROOT/"P268_baseline_audit"
scopes=[
 ("P115/P116","P115_*/reports/P115_GO_STOP_Decision.md","P115_*/src/generate115.py","P115_*/data/test/effects.csv",
  "Frozen C2 generation; D4 compared on common pools; preserve as B1/B2 roles."),
 ("P116","P116_*/reports/P116_GO_STOP_Decision.md","P116_*/src/analyze116.py","P116_*/data/test/effects.csv",
  "Exterior target confirmation, separate frozen cohorts and older checkpoint family."),
 ("P120–P134","P128_*/I*/GO_STOP_Decision.md","P128_*/src/*.py",None,
  "Geometry reconstruction candidates are not evidence for new C2 decoding."),
 ("P135–P140","P135_*/P138_GO_STOP_Decision.md","P135_*/src/*.py","P135_*/data/physical_pairs_summary.json",
  "Do not rerun MaxMin variants. Distinguish generated endpoints from subset choices."),
 ("P141–P158","P147_*/P153_GO_STOP_Decision.md","P147_*/src/budget153.py",None,
  "N01 budget and N03 SMC baseline. Prefix policies weak; actual equal-budget test needed."),
 ("P159","P159_periodic*/P159I*/P159I_GO_STOP_Decision.md","P159_periodic*/src/decoder159.py",
  "P159_periodic*/P159D*/quality_cpu_core/Per_Target_Quality.csv","PEAR trajectory efficiency/reversible encoding is not a new draft method."),
 ("P160–P166","P160_*/P166_GO_STOP_Decision.md","P160_*/src/*.py",None,
  "N12 reachability/N13 continuation counting, N18 minimal edit and N20 prefix reuse are direct local predecessors."),
 ("P167–P173","P167_*/P173_GO_STOP_Decision.md","P167_*/src/formal173.py",None,
  "F01 HNF certificates, F03 exact mask quotient, F04 compiling cutoffs, T01/T02/T03 and probability tests; no relaunch."),
 ("P174–P190","P190_*/P194*/P194*Decision*.md","P174_*/src/gain179.py","P190_*/data/P190_All_Request_Join.csv",
  "Graph diffusion lineage not reopened; C2 derives from frozen AR controls."),
 ("P195–P210","P206_*/reports/P210_GO_STOP_Decision.md","P195_*/src/ar.py","P225_*/data/discovery/per_target.csv",
  "Frozen P195 checkpoint and out-of-model proxies; DDCG/feedback training not reopened."),
 ("P211–P220","P216_*/P218*/P218*GO_STOP_Decision.md","P216_*/src/branch.py","P216_*/P218*/P218_Per_Target.csv",
  "Original narrow-time resource stop and later rerun kept separate; P211–P215 separate exact manifests unlocated."),
 ("P225–P246","P225_*/P246*/P246_GO_STOP_Decision.md","P225_*/src/campaign.py","P225_*/data/discovery/per_target.csv",
  "Already closed graph aux and legality losses retain original decisions."),
 ("P247–P250","P247_*/P250*/P250_GO_STOP_Decision.md","P247_*/src/prefix_audit.py",None,
  "Ordinary future graph prediction failed prerequisite; I02 tests exact short suffix probability only."),
 ("P251–P255","P251_*/P255*/P255_GO_STOP_Decision.md","P251_*/src/gco_audit.py","P251_*/data/eaml/discovery/per_target.csv",
  "EAML/GCO frozen; no retraining."),
 ("P256–P260","P256_*/P260*/P260_GO_STOP_Decision.md","P256_*/src/teacher.py","P256_*/data/apcl/discovery/per_target.csv",
  "APCL and weighted Best-of-K SFT frozen; supports can be reused for probes, not new label conclusions."),
 ("P107/P108","P108_*/reports/P108_B2_performance_baseline.md","P107_*/src/c2_aware_scheduler.py",
  "P107_*/reports/P107_per_request_latency.csv","Highest applicable historical live B2 and B3 comparison."),
 ("P96","P96_*/reports/P96_final_decision.md","P96_*/src/reconstruction_backend.py",
  "P96_*/data/per_request_before_catalogue.csv","Frozen structure reconstruction and CPU data joins."),
]
assets=[]
for label,md,src,res,note in scopes:
    paths={key:sorted(p for p in E.glob(m) if p.is_file()) if m else []
           for key,m in (("decision",md),("source",src),("raw_result",res))}
    for kind, group in paths.items():
        if not group:
            assets.append(dict(group=label,kind=kind,path="",sha256="",records="",snippet="unavailable or not registered",reuse=note))
        for p in group[:2]:
            data=p.read_bytes()
            lines=data.decode().splitlines()
            n=(len(lines)-1 if p.suffix==".csv" else len(lines))
            detail=""
            if kind=="decision":
                detail=" ".join(x for x in lines[:8] if x.strip())[:380]
            elif p.suffix==".csv":
                detail=lines[0][:220]
            else:detail=next((x for x in lines if x.strip()),"")[:220]
            assets.append(dict(group=label,kind=kind,path=str(p),sha256=sha256(data).hexdigest(),records=n,snippet=detail,reuse=note))
for p in sorted(E.glob("P16[0-6]_*/**/GO_STOP_Decision.md"))[:16]:
    data=p.read_bytes();lines=data.decode().splitlines()
    assets.append(dict(group="P160–P166 extra",kind="decision",path=str(p),sha256=sha256(data).hexdigest(),records=len(lines),
                       snippet=" ".join(x for x in lines[:6] if x.strip())[:300],reuse="Direct search, repair or runtime precedent"))
with (A/"P268_Historical_Evidence.csv").open("x",newline="") as f:
    w=csv.DictWriter(f,list(assets[0]))
    w.writeheader();w.writerows(assets)
print("History evidence records",len(assets),sum(bool(r["path"]) for r in assets),flush=True)
