"""Recompute GPU and delivery speed from paired exact-request receipts."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave2/src"))
from audit_pipeline import compare, digest, generation_identity

ARMS=("bucket8","grouped")


def read(path):
    return json.loads(path.read_bytes())


def generation(folder):
    result=read(folder/"results.json")
    by_pool={}
    for file in sorted(folder.glob("pool_*.json")):
        rows=read(file)["requests"]
        assert len(rows)==3
        by_pool[file.name]=[generation_identity(row) for row in rows]
    assert len(by_pool)==8 and result["gpu"].endswith("4090")
    tasks=result["measurements"]
    warm=result["ended"]-result["started"]
    return dict(gpu=result["gpu"],weights=result["weights"],engine_wall_s=warm,
        setup_through_final_s=result["ended"]-result["setup"],
        first_pool_after_setup_s=min(r["published"] for r in tasks)-result["setup"],
        median_pool_after_setup_s=median(r["published"] for r in tasks)-result["setup"],
        max_allocated_bytes=result.get("max_allocated_bytes"),
        max_reserved_bytes=result.get("max_reserved_bytes"),
        capture_s=sum(r["capture_s"] for r in tasks),native=sum(r["native"] for r in tasks)),by_pool


def panel(raw,b,phase):
    names={arm:raw/f"353-{phase}-{b}-{arm}" for arm in ARMS}
    gen={arm:(folder if phase=="device" else folder.with_name(folder.name+"-generate"))
         for arm,folder in names.items()}
    if any(not (folder/"results.json").exists() for folder in gen.values()):
        return None
    if phase=="live" and any(not (folder/"startup_schedule.json").exists() for folder in names.values()):
        return None
    data={arm:generation(folder) for arm,folder in gen.items()}
    a,first=data["bucket8"]
    c,second=data["grouped"]
    assert first.keys()==second.keys()
    matches=sum(x==y for key in first for x,y in zip(first[key],second[key],strict=True))
    result=dict(arms={key:val[0] for key,val in data.items()},exact_requests=matches,total_requests=24,
        engine_reduction_pct=100*(1-c["engine_wall_s"]/a["engine_wall_s"]),
        startup_and_engine_reduction_pct=100*(1-c["setup_through_final_s"]/a["setup_through_final_s"]))
    if phase=="live":
        summaries,evidence={},{}
        for arm,folder in names.items():
            summaries[arm],evidence[arm]=digest(folder)
        parity=compare(evidence["bucket8"],evidence["grouped"])
        full=all(v["full"] and len(v["pools"])==8 for v in summaries.values())
        throughput_gain=100*(summaries["grouped"]["cifs_min"]/summaries["bucket8"]["cifs_min"]-1)
        result.update(system=summaries,parity=parity,fully_delivered=full,throughput_gain_pct=throughput_gain,
            system_pass=(full and matches==24 and all(parity.get(x,False)
                for x in ("new_requests","geometry","proxy","d4")) and throughput_gain>=10))
    return result


def main():
    p=ArgumentParser()
    p.add_argument("experiment",type=Path)
    a=p.parse_args()
    raw=a.experiment/"raw"
    evidence={}
    for phase in ("device","live"):
        panels={b:record for b in ("a","b") if (record:=panel(raw,b,phase)) is not None}
        if panels:
            evidence[phase]=panels
    evidence["system_pass"]=len(evidence.get("live",{}))==2 and all(
        row["system_pass"] for row in evidence["live"].values())
    (raw/"353-audit.json").write_text(json.dumps(evidence,indent=2)+"\n")


if __name__=="__main__":
    main()
