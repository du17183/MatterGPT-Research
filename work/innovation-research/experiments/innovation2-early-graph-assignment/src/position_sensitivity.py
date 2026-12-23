"""Check an optimistic choice of matching step and a real archived terminal witness."""
from collections import Counter
import json
from pathlib import Path
import sys

from assignment import coordinate, make_lane
from endpoint_scan import endpoint_lane
from upper_cpu import ROOT, observation_records, q01, q07, read, save, upper

REF = ROOT.parents[3] / "slices-inverse-generation"
sys.path.insert(0,str(REF/"archive/project/experiments/P65_evaluation_reliability_audit/src"))
from reference65 import matcher, pair
from pymatgen.core import Structure


def archival_match(panel, observed):
    # Q07 frozen end-stage layout. Reuse original endpoints and the real variant endpoint.
    folder = ROOT.parent/"innovation2-q07"
    f = next(p for p in (folder/"config").glob("roster-*.json")
             if any(x["structure_group"]==panel.target["structure_group"] for x in read(p)))
    block = f.stem[-1]
    i = next(i for i,r in enumerate(read(f)) if r["structure_group"]==panel.target["structure_group"])
    phase = panel.name.split("-",1)[1]
    source = folder/"raw/pool-audit"/f"{phase}-{block}-g0-{i:03d}"/"six"
    original = read(source/"evaluation/work/endpoint_records.json")
    refs = []
    for w in observed["witnesses"]:
        if not w["same_seed"]:
            continue
        alt, = [loc for arm,_,loc in panel.variants if arm==w["arm"]]
        endpoint = read(alt/"evaluation/work/endpoint_records.json")[w["donor_slot"]]["geometry"]
        assert endpoint["valid"]
        candidate = Structure.from_dict(read(Path(endpoint["structure_json"])))
        matches, asymmetric = [], []
        m = matcher()
        for slot,row in enumerate(original):
            g = row["geometry"]
            if not g["valid"]:
                continue
            compare = Structure.from_dict(read(Path(g["structure_json"])))
            same, asym = pair(m,candidate,compare)
            if same:
                matches.append(slot)
            if asym:
                asymmetric.append(slot)
        refs.append(dict(target=panel.target["structure_group"],lane=w["lane"],donor=w["arm"],
            seed=panel.rows[w["lane"]]["reconstruction_seed"],matches_base_slots=matches,asymmetric=asymmetric,
            realized_e3_candidate_is_new=not matches,original_pool_oracle=observed["oracle"]))
    return refs


def main():
    archive=read(ROOT/"raw/endpoint-bound.json")["panels"]
    old={(name,t["target"]): t for name,p in archive.items() for t in p["targets"]}
    totals={key:Counter() for key in archive}
    witnesses=[]
    results=[]
    for p in list(q01())+list(q07("pilot"))+list(q07("holdout")):
        previous=old[p.name,p.target["structure_group"]]
        oracle=previous["oracle"]
        valid, pairs, _, _=observation_records(p)
        words=[r["slices"].split() for r in p.rows]
        cut=next(i for i,w in enumerate(words[0]) if w.isdecimal())
        best=oracle
        best_location=None
        for scan in previous["scans"]:
            group=scan["rows"]
            if scan.get("mismatch"):
                val=upper(oracle,valid,pairs,range(6))
            else:
                proposal=[]
                phase=scan["phase"]
                for row in group:
                    i,prefix=row["slot"],words[row["slot"]][:row["position"]]
                    proposal.append(make_lane(prefix,cut,row["original"],row["support"]) if phase==2
                                    else endpoint_lane(prefix,cut,row["original"],row["support"],phase))
                choice, _=coordinate(proposal)
                affected=[r["slot"] for r, x in zip(group,choice,strict=True) if r["original"]!=x]
                val=upper(oracle,valid,pairs,affected)
            if val>best:
                best=val
                best_location=dict(edge=scan["edge"],phase=scan["phase"])
        assert best >= previous["ceiling"]
        totals[p.name].update(compositions=1,original_oracle=oracle,any_step_ceiling=best,
                              gain_pools=int(best>oracle))
        results.append(dict(panel=p.name,target=previous["target"],oracle=oracle,
                            any_step_ceiling=best,best_location=best_location))
        if p.variants and previous["witnesses"]:
            witnesses.extend(archival_match(p,previous))
    save(ROOT/"raw/position-sensitivity.json",dict(totals=totals,targets=results,witnesses=witnesses))
    print(json.dumps(dict(totals=totals,witnesses=witnesses),indent=2))


if __name__=="__main__":
    main()
