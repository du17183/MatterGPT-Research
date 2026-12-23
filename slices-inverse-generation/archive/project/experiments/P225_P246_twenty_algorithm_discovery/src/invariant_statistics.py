"""Evaluate the extra exploratory candidate with the same endpoint definitions."""
from collections import defaultdict
from pathlib import Path
import json
from pymatgen.core import Structure
from reference65 import matcher
import summary_metrics as sm

def main():
    original=sm.D
    sm.D=sm.ROOT/"data/i16/discovery"
    raw={x["row_id"]:x for x in map(json.loads,(sm.D/"raw.jsonl").open())}
    pools=sm.read(sm.D/"pools.json")
    geom={r["row_id"]:r["geometry"] for r in sm.read(sm.D/"evaluation/work/endpoint_records.json")}
    assert len(raw)==len(geom)==192 and sum(len(p["rows"]) for p in pools)==192
    valid={q["geom_sha"]:Structure.from_dict(sm.read(Path(geom[q["id"]]["structure_json"])))
           for p in pools for q in p["rows"] if q["valid"]}
    novelty=sm.references(valid,matcher())
    groups=defaultdict(list)
    for p in pools:
        for row in p["rows"]:
            st=valid.get(row["geom_sha"])
            row["novel"]=novelty[row["geom_sha"]] if st is not None else None
            row["reduced_composition"]=st.composition.reduced_formula if st is not None else None
        groups[p["policy"]].append(sm.stats(p,list(range(len(p["rows"]))),raw))
    sm.write(sm.D/"pools_with_novelty.json",pools)
    sm.emit(sm.D/"per_target.csv",[r for rr in groups.values() for r in rr])
    import csv
    with (original/"per_target.csv").open() as f:
        for row in csv.DictReader(f):
            if row["arm"]=="B3":
                groups["B3"].append({k:(v if k in ("target","arm") else None if v=="" else float(v))
                                     for k,v in row.items()})
    compare={f"I16-{b}":{m:sm.paired(groups["I16"],groups[b],m) for m in sm.METRICS}
              for b in ("I16_null","B3")}
    st=compare["I16-I16_null"]
    d=st["unique"]
    a,b=map(lambda k:sm.mean(r["samecomp_geometry"] for r in groups[k]),("I16","I16_null"))
    gates=dict(reliable=bool(d["ci"][0]>0),practical=bool(d["diff"]>=.03),reasonable=bool(st["reasonable"]["diff"]>=-.02),
               eform=bool(st["eform_hit"]["diff"]>=-.02),gap=bool(st["gap_hit"]["diff"]>=-.02),
               samecomp=(None if a is None or b is None else bool(a>=.95*b)))
    arms={}
    for k,rr in groups.items():
        n=sum(r["n"] for r in rr)
        arms[k]=dict(requests=int(n),**{m:sum(r[m] for r in rr)/n for m in sm.RATES},
                     **{m:sm.mean(r[m] for r in rr) for m in sm.METRICS if m not in sm.RATES})
    sm.write(sm.D/"statistics.json",dict(arms=arms,comparisons=compare,gates=gates,
         status="PILOT_GO" if all(gates.values()) else "STOP_AT_PILOT",
         holdout_opened=False,scope="exploratory on the same discovery targets"))
if __name__=="__main__":
    main()
