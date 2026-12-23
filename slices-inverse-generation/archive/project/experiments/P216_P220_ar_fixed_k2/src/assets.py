"""Frozen asset identities and disjoint public Validation/Calibration panels."""
import csv
import json
from pathlib import Path
import numpy as np
from branch import ROOT, digest, sha
from data189 import read_rows

E = ROOT.parent
P195 = E/"P195_P199_property_conditioned_diffusion"
P200 = E/"P200_P205_downstream_aware_composition_generation"
P206 = E/"P206_P210_downstream_distribution_guidance"
CP = P195/"data/training/AR/step3000.pt"
CHECKPOINT_SHA = "11b05527f4438ef111a6754b725e60a7fab49f664ee66de55364b838281aab2f"


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    with path.open("x") as stream:
        json.dump(value,stream,indent=2,allow_nan=False)
        stream.write("\n")


def assert_inputs():
    proof = read(P200/"data/frozen_parent.json")
    checks = {str(P195/p):proof[p] for p in ("src/ar.py","src/evaluation.py","data/labels.npz",
        "data/data_receipt.json","data/generation_panels.json","data/training/AR/step3000.pt")}
    assert checks[str(CP)] == CHECKPOINT_SHA
    cfg = read(P195/"data/training/AR/config.json")
    source = E.parent/"repositories/SLICES-v4.0.2/MatterGPT/1_train_generate/model.py"
    checks[str(source)]=cfg["source_model_sha"]
    p = E/"P30_constrained_curriculum/src/mask30.py"
    checks[str(p)]="a5427f8aa303644e694ae98060387914dbd983a3689d2e793252608cd82b3e2f"
    for path,h in checks.items():
        if sha(path)!=h:
            raise ValueError(f"Frozen identity mismatch: {path}")
    return checks


def prepare():
    checks = assert_inputs()
    rows = list(read_rows())
    labels = np.load(P195/"data/labels.npz")
    y = labels["y"]
    assert len(rows)==len(y)
    train = (y[labels["Train"]]-labels["loc"])/labels["scale"]
    lo,hi = np.quantile(train,[.01,.99],axis=0)
    previous = set()
    sources = [
        P195/"data/generation_panels.json", P200/"data/targets.json", P206/"data/p208_targets.json",
        E/"P180_P184_gauge_feasible_discrete_diffusion/P184_independent_generation/P184_Discovery_Targets.csv",
        E/"P185_P189_periodic_multiedge_diffusion/data/panel_manifest.csv",
        E/"P190_P194_node_coverage_constrained_diffusion/data/P190_All_Request_Join.csv"]
    source_rows = {row["id"]:row for row in rows}
    used_y = set()
    for p in sources:
        checks[str(p)]=sha(p)
        if p.suffix==".csv":
            with p.open() as f:
                previous.update(r["composition"] for r in csv.DictReader(f))
        else:
            content=read(p)
            records=content if isinstance(content,list) else [a for batch in content.values() for a in batch]
            for a in records:
                previous.add(source_rows[a["id"]]["composition"])
                used_y.add(tuple(np.round([a["e"],a["b"]],9)))
    used_y.update(tuple(np.round(y[i],9)) for i,r in enumerate(rows) if r["composition"] in previous)
    scopes={}
    for split, name, n in (("Validation","validation",16), ("Calibration","discovery",32)):
        panel = []
        for i in sorted(labels[split],key=lambda x:digest(["P218 target draw",name,rows[x]["id"]])):
            row = rows[i]
            v = tuple(np.round(y[i],9))
            if row["composition"] in previous or v in used_y:
                continue
            xy = (y[i]-labels["loc"])/labels["scale"]
            local = int((np.linalg.norm(train-xy,axis=1)<=.25).sum())
            if not ((lo<=xy).all() and (xy<=hi).all() and local>=8):
                continue
            target = dict(id=row["id"],e=float(y[i,0]),b=float(y[i,1]),cond=xy.tolist(),
                          support=local,split=split,composition_sha=digest(row["composition"]))
            panel.append(target)
            previous.add(row["composition"])
            used_y.add(v)
            if len(panel)==n:
                break
        if len(panel)!=n:
            raise ValueError(f"Target shortage: {name}, {len(panel)}/{n}")
        scopes[name]=panel
    write(ROOT/"manifests/targets.json",scopes)
    write(ROOT/"manifests/identities.json",dict(sources=checks,policy_sha=sha(ROOT/"manifests/pilot_prereg.md"),
        targets_sha=sha(ROOT/"manifests/targets.json"),sealed_P146_final_accessed=False,
        labels_support=dict(low=lo.tolist(),high=hi.tolist())))
    print("Target and source locks",(len(scopes["validation"]),len(scopes["discovery"])),flush=True)


if __name__=="__main__":
    prepare()
