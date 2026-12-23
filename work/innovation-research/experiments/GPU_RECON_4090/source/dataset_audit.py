"""Persist development and historical stress rosters with identity evidence."""
import csv
import hashlib
import json
from pathlib import Path
import sys

root=Path(sys.argv[1])
data=root/"datasets"
previous=root.parent/"N14_deep_4090"
rosters={}
groups=set()
chemistries=set()
hashes=set()
for name in ("D_dev","D_cal","D_reserve"):
    path=data/(name+".local.json")
    rows=json.loads(path.read_bytes())
    for row in rows:
        assert row["structure_group"] not in groups
        assert row["composition"] not in chemistries
        assert row["raw_sha256"] not in hashes
        assert hashlib.sha256(row["raw"].encode()).hexdigest()==row["raw_sha256"]
        groups.add(row["structure_group"])
        chemistries.add(row["composition"])
        hashes.add(row["raw_sha256"])
    rosters[name]=dict(rows=len(rows),file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
receipts=[]
for f in (root/"stage6_heterogeneous_pipeline/g01-staged").glob("pool_*/draw-*/receipt.json"):
    row=json.loads(f.read_bytes())
    result=row["result"]
    phase=result["diagnostics"].get("phase_seconds",{})
    if (f.parent/"before_relax.json").exists():
        id=row["case"]
        parsed=row["parsed"] or {}
        receipts.append((f.parent/"before_relax.json",dict(case=id,relax_seconds=phase.get("relax",0),
                        atoms=parsed.get("atoms"),converged=result["diagnostics"].get("relax_converged"),
                        use="MEASURED_DEVELOPMENT_STRESS_ONLY")))
stress=sorted(receipts,key=lambda item:(not bool(item[1]["converged"]),item[1]["relax_seconds"],item[1]["atoms"] or 0),reverse=True)[:8]
stress.extend((path,dict(case=path.parent.name,use="HISTORICAL_N13_ANOMALY"))
              for path in sorted((previous/"audit/n13_rerun").glob("*/before_relax.json")))
rows=[dict(path=str(path.relative_to(root.parent)),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),**receipt)
      for path,receipt in stress]
(data/"D_stress.local.json").write_text(json.dumps(rows,indent=2)+"\n")
(data/"split_receipt.json").write_text(json.dumps(dict(splits=rosters,
    identity_rules=["disjoint reduced composition","disjoint structure and raw SHA groups"],
    selection="frozen prior identity inventory screened for previous exposures and N14 groups",
    stress=len(rows),stress_is_independent=False,formal="NOT_RUN_WITHOUT_DEVELOPMENT_PASS"),indent=2)+"\n")
