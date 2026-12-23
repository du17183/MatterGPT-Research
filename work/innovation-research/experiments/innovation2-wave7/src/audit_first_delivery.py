"""Measure usable result latency, with complete and exact output as a guardrail."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median

from audit_staged import compare,digest,path_trace,read

ARMS=("lazy","proxy-eager","fenced")


def delivery(folder,clock):
    pools={}
    for sub in sorted(folder.glob("pool_*")):
        receipt=sub/"pipeline_result.json"
        if receipt.is_file():
            data,=read(receipt)["pools"]
            if data["selected_valid"]>0:
                pools[sub.name]=read(sub/"evaluation_runtime.json")["end"]-clock["start"]
    first=min(pools.items(),key=lambda item:item[1]) if pools else None
    return dict(first_usable_pool=first[0] if first else None,first_usable_s=first[1] if first else None,
                median_usable_s=median(pools.values()) if pools else None,usable_pool_s=pools)


def main():
    p=ArgumentParser()
    p.add_argument("experiment",type=Path)
    args=p.parse_args()
    raw=args.experiment/"raw"
    blocks={}
    for b in ("a","b"):
        names={arm:raw/f"356-live-{b}-{arm}" for arm in ARMS}
        if any(not (v/"startup_schedule.json").exists() for v in names.values()):
            continue
        arms,evidence={},{}
        for arm,folder in names.items():
            summary,evidence[arm]=digest(folder)
            timing=delivery(folder,read(folder/"runtime.json"))
            trace=path_trace(folder)
            first_publication=min(x["publish_s"] for x in trace["pools"])
            arms[arm]=dict(**summary,**timing,first_gpu_publication_s=first_publication)
        parity={arm:compare(evidence["lazy"],evidence[arm]) for arm in ARMS}
        complete=all(x["full"] and len(x["pools"])==8 and all(g["requests"]==3 for g in x["pools"])
                     for x in arms.values())
        same=all(x.get(k,False) for x in parity.values() for k in ("new_requests","geometry","proxy","d4"))
        speed={}
        throughput={}
        for baseline in ("lazy","proxy-eager"):
            a,c=arms[baseline],arms["fenced"]
            times=(a["first_usable_s"],c["first_usable_s"])
            speed[baseline]=100*(1-times[1]/times[0]) if all(times) else None
            throughput[baseline]=100*(c["cifs_min"]/a["cifs_min"]-1) if a["cifs_min"] else None
        gate=complete and same and all(v is not None and v>=-5 for v in throughput.values()) and (
            speed["lazy"] is not None and speed["lazy"]>=20 and
            speed["proxy-eager"] is not None and speed["proxy-eager"]>=10)
        blocks[b]=dict(arms=arms,parity=parity,complete=complete,latency_improvement_pct=speed,
            throughput_gain_pct=throughput,passes=gate)
    (raw/"356-audit.json").write_text(json.dumps(dict(blocks=blocks,
        passes=len(blocks)==2 and all(x["passes"] for x in blocks.values())),indent=2)+"\n")


if __name__=="__main__":
    main()
