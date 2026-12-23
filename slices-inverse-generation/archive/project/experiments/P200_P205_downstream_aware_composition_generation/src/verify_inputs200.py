"""Check actual packets, same-input crossovers, probabilities, and cohort guarantees."""
from collections import Counter,defaultdict
from math import isfinite
from pathlib import Path
import numpy as np
from data189 import dump,sha
from prepare200 import D,OLD,read
from stats200 import lines,composition_key

panel=read(D/"targets.json")
assert all(set(q).isdisjoint({"atoms","n_atoms","structure","crystal_system","symbol"}) for p in panel.values() for q in p)
assert {q["id"] for q in panel["factorial"]}.isdisjoint(q["id"] for q in panel["response"])
assert len({q["composition_audit_sha"] for key in ("factorial","response") for q in panel[key]})==56
assert sha(D/"targets.json")==read(D/"targets_receipt.json")["sha"]
replay=read(D/"historical_replay_receipt.json")
assert replay["rows"]==256 and not replay["failures"]
parents=tuple(OLD/f"data/p197_{tag}/raw.jsonl" for tag in ("ar","diff"))
old={q["row_id"]:q for f in parents for q in lines(f) if q["task"]=="B" and q["arm"] in {"AR_C2","D3"}}
for row in lines(D/"p200_historical_replay.jsonl"):
    base=old[row["row_id"]]
    assert all(row[k]==base[k] for k in ("reconstruction_seed","condition","reference_gap","step","target_system"))
out={"historical_reconstruction_seed_and_conditions_equal":len(old)}
for stage in ("p200_factorial","p201_response"):
    h=D/stage
    pp=lines(h/"proposals.jsonl")
    rr=lines(h/"raw.jsonl")
    rece=read(h/"generation_receipt.json")
    assert sha(h/"raw.jsonl")==rece["output_sha"]
    assert sha(h/"proposals.jsonl")==rece["proposals_sha"]
    assert 1536==len(rr)==len({q["row_id"] for q in rr})
    assert all(v["known_atoms"] is None and v["target_system"]=="UNKNOWN" for v in rr)
    key={f'{q["target_id"]}:{q["policy"]}:{q["draw_index"]}':q for q in pp}
    assert len(key)==len(pp)
    n=ok=fail=order=0
    for v in pp:
        atoms=v["canonical_atoms"]
        if v["comp_status"]=="VALID":
            assert 0<len(atoms)<=20 and Counter(atoms)==Counter(v["native_atoms"])
            assert dict(v["counts"])==Counter(atoms)==dict(composition_key(atoms))
        else:
            fail+=1
        order+=v["native_atoms"]!=atoms
        for step in v["proposals"]:
            assert 0<step["p"]<=1 and step["distribution"][step["token_id"]]==step["p"]
            assert abs(sum(step["distribution"])-1)<1e-5 and all(isfinite(x) and x>=0 for x in step["distribution"])
            n+=1
    for r in rr:
        v=key[r["composition_packet_id"]]
        if r.get("case")!="native":
            assert r["atom_symbols"]==v["canonical_atoms"] if v["comp_status"]=="VALID" else r["atom_symbols"]==[]
            assert Counter(r["raw_slices"].split()[:len(r["atom_symbols"])])==Counter(r["atom_symbols"]) or not r["raw_slices"]
        ok+=bool(r["status"]=="ACCEPTED")
    pooled=Counter((r["arm"],r["comp_group"]) for r in rr)
    assert all(v==8 for v in pooled.values())
    if stage=="p200_factorial":
        G={
            (r["arm"],r["comp_group"],r["draw_index"]):r for r in rr}
        for q in panel["factorial"]:
            t=q["id"]
            for j in range(8):
                for a,b in (("X00","X01"),("X10","X11")):
                    A=G[a,t,j]; B=G[b,t,j]
                    assert A["condition"]==B["condition"] and A["reference_gap"]==B["reference_gap"]
                    assert A["composition_packet_id"]==B["composition_packet_id"] and A["atom_symbols"]==B["atom_symbols"]
    out[stage]=dict(proposals=len(pp),topology_requests=len(rr),accepted_graph_requests=ok,
                    recorded_proposal_distributions=n,invalid_compositions=fail,canonically_reordered=order,
                    proposal_order_by_policy={p:sum(v["policy"]==p and v["native_atoms"]!=v["canonical_atoms"] for v in pp)
                                              for p in sorted({q["policy"] for q in pp})})
dump(D/"input_verification.json",out)
print(out)
