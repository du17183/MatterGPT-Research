"""Recompute W41 selection losses and index prior repair mechanisms."""
from collections import defaultdict,Counter
from hashlib import sha256
import re

from locations import ROOT,W41,ARCHIVE,EXPS,read,save
from periodic import Graph


def index_history():
    pattern=re.compile(r"inpaint|repair|resampl|regenerat|suffix|splice|rollout|局部|修复|后缀|重生成|重抽|重采|编辑|交叉",re.I)
    named=list(ARCHIVE.glob("P*"))+list(EXPS.glob("innovation2-*"))
    found={}
    scan=Counter()
    for folder in sorted(named):
        if folder==ROOT:
            continue
        # The archive has nested P-series, and W/Q evidence generally lives in reports.
        paths=[*folder.glob("*.md"),*folder.glob("reports/*.md"),
               *folder.glob("P*/reports/*.md"),*folder.glob("P*/*Decision.md"),
               *folder.glob("manifests/*addendum.md")]
        if not paths:
            continue
        entries={}
        for path in sorted(set(paths)):
            scan["reports_read"]+=1
            raw=path.read_bytes()
            text=raw.decode("utf-8",errors="replace")
            relevant=[x.strip()[:320] for x in text.splitlines() if pattern.search(x)]
            if relevant:
                entries[str(path.relative_to(ROOT.parents[1]))]=dict(sha256=sha256(raw).hexdigest(),hits=len(relevant),sample=relevant[:7])
        if entries:
            found[folder.name]=entries
    scan["experiment_dirs_with_matches"]=len(found)
    save(ROOT/"raw/history-index.json",dict(counts=scan,experiments=found))
    return scan


def key(record):
    return Graph.parse(record["slices"]).quotient()


def audits():
    raw=W41/"raw"
    e3=read(raw/"cross-arm-results.json")
    annotated={ (row["group"],row["seed"],row["pool"]):row for row in e3["per_pool"] if row["base"]=="a0"}
    summary=Counter()
    inventory=[]
    lost=[]
    for path in sorted(raw.glob("live-*-a3-generate/proposal-ledger/*.json")):
        case=path.parent.parent.name.removesuffix("-a3-generate")
        group,seedpart=case.removeprefix("live-").rsplit("-",1)
        seed=int(seedpart.removeprefix("s"))
        pool=int(path.stem)
        target_pool=lambda arm:raw/f"{case}-{arm}"/f"pool_{pool:03d}"
        generation=lambda arm:read(raw/f"{case}-{arm}-generate/proposal-ledger/{path.name}")
        arm0=generation("a0")
        trials=read(path)
        a0found=arm0["proposals"]
        rows=trials["proposals"]
        select=set(trials["selected"])
        a3_queue=read(target_pool("a3")/"queue.json")
        route={r["proposal_index"]:r["request_id"] for r in a3_queue}
        reverse0={r["request_id"]:r["proposal_index"] for r in read(target_pool("a0")/"queue.json")}
        d4path=target_pool("a3")/"pipeline_result.json"
        d4=read(d4path)["pools"][0] if d4path.exists() else None
        measured={r["id"]:r for r in read(target_pool("a3")/"pools.json")[0]["rows"]} if d4 else {}
        keys={i:key(row) for i,row in enumerate(rows) if row["native_parse"]}
        strict={i:Graph.parse(row["slices"]).shape()[0] for i,row in enumerate(rows) if row["native_parse"]}
        chosen_classes=set()
        reps=set()
        if d4:
            for req in d4["selected_ids"]:
                r=measured[req]
                if r["valid"] and r["e3"] not in chosen_classes:
                    reps.add(req)
                    chosen_classes.add(r["e3"])
        assert all((x["slices"],x["tape_sha"],x["status"])==(y["slices"],y["tape_sha"],y["status"])
                   for x,y in zip(a0found[:4],rows[:4],strict=True))
        for i,row in enumerate(rows):
            if not row.get("edited"):
                continue
            in_b3=i in select
            repeated=[j for j,k in keys.items() if j!=i and k==keys[i]]
            strict_previous=[j for j,k in strict.items() if j<i and k==strict[i]]
            components,rank=Graph.parse(row["slices"]).shape()[1:]
            entry=dict(group=group,seed=seed,pool=pool,target=row["target_id"],slot=i,
                       duplicate_original=[j for j in repeated if j<4],duplicate_editor=[j for j in repeated if j>=4],
                       earlier_strict_duplicate=strict_previous,components=components,rank=rank,
                       in_b3=in_b3,proposal_index=i,reasonable="UNKNOWN",d4_class_representative="UNKNOWN")
            if in_b3:
                req=route[i]
                value=measured.get(req)
                entry.update(request=req,reasonable=bool(value and value["valid"]),d4_class_representative=req in reps)
            # W41 fixed choose() first passes native connected rank-three distinct
            # strict keys, then other native keys, then fallback in input order.
            entry["disposition"]=("B3" if in_b3 else "LOWER_TIER_AND_ORDER" if components!=1 or rank!=3
                                  else "STRICT_DUPLICATE_AND_ORDER" if strict_previous else "FIXED_ORDER")
            inventory.append(entry)
            summary[entry["disposition"]]+=1
            summary["canonical_repeats_original"]+=bool(entry["duplicate_original"])
            summary["canonical_repeats_editor"]+=bool(entry["duplicate_editor"])
            summary["reasonable_edited"]+=entry["reasonable"] is True
            summary["d4_rep_edited"]+=entry["d4_class_representative"] is True
        cross=annotated[group,seed,pool]
        for req,outcome in cross["lost"].items():
            if outcome!="NEW":
                continue
            lane=reverse0[req]
            other=measured.get(route[lane]) if lane in route else None
            attribution=("REMOVED_FULL_GENERATION_SLOT" if lane>=4 else
                         "RETAINED_BUT_ROUTED_OUT" if lane not in select else
                         "SELECTED_RECONSTRUCTION_INVALID" if not other or not other["valid"] else
                         "SELECTED_ALTERNATIVE_E3_OUTCOME")
            lost.append(dict(group=group,seed=seed,pool=pool,target=a0found[lane]["target_id"],a0_request=req,
                             original_lane=lane,attribution=attribution))
    assert len(inventory)==87 and summary["B3"]==10 and len(lost)==7
    save(ROOT/"raw/w41-utilization.json",dict(summary=summary,edits=inventory,baseline_losses=lost,
             retained_full_seed_and_text_equal=192,loss_counts=Counter(x["attribution"] for x in lost)))
    return summary


if __name__=="__main__":
    print("history",dict(index_history()),flush=True)
    print("utilization",dict(audits()),flush=True)
