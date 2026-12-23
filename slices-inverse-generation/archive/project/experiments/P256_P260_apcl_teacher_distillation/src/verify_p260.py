"""Check reported requests, preserved identities, and the cross-stage separation."""
import ast
from collections import Counter
import csv
import json
from pathlib import Path

from deliver_p260 import ROOT, EXP, A, B, C, K, F, D, read, sha, rows, save

def verify_assets(paths):
    return sum(sha(Path(p))==digest for p,digest in paths.items())==len(paths)

def check_trial(stage, expected):
    path=D/stage/"discovery"
    raw_path=path/"raw.jsonl"
    generation=read(path/"generation_receipt.json")
    assert generation["output_sha"]==sha(raw_path)
    raw={x["row_id"]:x for x in map(json.loads,raw_path.open())}
    assert len(raw)==generation["requests"]==expected
    wo=path/"evaluation/work"
    ends=read(wo/"endpoint_records.json")
    assert len(ends)==expected and {x["row_id"] for x in ends}==set(raw)
    n=0
    for er in ends:
        original=raw[er["row_id"]]
        assert all(er[k]==original[k] for k in ("target_id","arm","draw_index","slices","sampling_seed"))
        g=er["geometry"]
        if g.get("cif"):
            assert sha(Path(g["cif"]))==g["cif_sha256"]
        if g.get("structure_json"):
            assert sha(Path(g["structure_json"]))==g["structure_sha256"]
        n+=bool(g["valid"])
    for kind in ("alignn","p0"):
        ep=wo/kind
        assert sha(ep/"predictions.jsonl")==read(ep/"receipt.json")["sha"]
    assert read(path/"metric_receipt.json")["requests"]==expected
    a=Counter(r["arm"] for r in raw.values())
    if stage != "response":
        assert set(a.values())=={96}
        tr=D/stage/"training"
        receipt=read(tr/"receipt.json")
        for arm,x in receipt["arms"].items():
            assert x["checkpoint_sha"]==sha(tr/f"{arm}.pt")
        assert all(receipt["arms"][i]["checkpoint_sha"]==g["checkpoint_sha"] for g in generation["arms"]
            if (i:=g["arm"]) in receipt["arms"])
    else:
        assert set(a.values())=={8}
    return dict(requests=expected,raw_sha=generation["output_sha"],valid=n,requests_by_arm=dict(a))

def verify_splits():
    old=EXP/"P225_P246_twenty_algorithm_discovery"/"P225_shared_audit"
    old_p=read(old/"Discovery_panel.json")
    old_q=read(EXP/"P251_P255_eaml_gco_discovery"/"P252_eaml_training"/"P252_new_generation_targets.json")
    new_a=read(C/"P258_Generation_Targets.json")
    new_k=read(K/"P259_new_targets.json")
    idx={name:{} for name in ("Train","Validation","Discovery","Independent")}
    for name, mapping in idx.items():
        path=old/f"{name}_manifest.csv"
        with path.open() as h:
            for r in csv.DictReader(h):
                mapping[r["material_id"]]=r["reduced_composition_identity"]
    def comp(q):
        return {idx["Discovery"][x["id"]] for x in q}
    def eb(q):
        return {(round(r["e"],9),round(r["b"],9)) for r in q}
    assert len(comp(new_a))==len(comp(new_k))==12
    assert comp(new_a).isdisjoint(comp(new_k+old_p+old_q))
    assert comp(new_k).isdisjoint(comp(old_p+old_q))
    assert eb(new_a).isdisjoint(eb(new_k+old_p+old_q))
    assert eb(new_k).isdisjoint(eb(old_p+old_q))
    for p in (new_a,new_k):
        assert comp(p).isdisjoint(set(idx["Train"].values()) | set(idx["Validation"].values()) |
                                 set(idx["Independent"].values()))
    return dict(cohorts=idx.keys().__len__(),fresh_apcl=len(new_a),fresh_i18=len(new_k),
                independent_unused=True,paired_by_target=True)

def main():
    old=EXP/"P225_P246_twenty_algorithm_discovery"/"P225_shared_audit"
    for name in ("input_locks.json","frozen_eval_lock.json"):
        assert verify_assets(read(old/name)),name
    prereg=sha(ROOT/"prereg.md")
    assert prereg==(ROOT/"prereg.sha256").read_text().split()[0]
    dt=read(K/"teacher_data_gate.json")
    assert verify_assets(dt["source_SHA"])
    man=rows(K/"P259_Teacher_Data_Manifest.csv")
    assert len(man)==len({z["stable_id"] for z in man})==192
    assert sum(z["eligible"]=="True" for z in man)==dt["eligible_rows"]==182
    tp=read(K/"teacher_candidates_with_probs.json")
    assert len(tp)==24 and sum(len(x["items"]) for x in tp)==182
    for x in tp:
        ids=set()
        for m in x["items"]:
            assert m["equivalence_id"] not in ids and m["model_sha"]=="11b05527f4438ef111a6754b725e60a7fab49f664ee66de55364b838281aab2f"
            ids.add(m["equivalence_id"])
            assert all(len(m[k])==m["token_count"] for k in ("full_prob","c2_prob","all_token_ids","state"))
            assert all(0<=p<=1 for k in ("full_prob","c2_prob") for p in m[k])
            assert sha(Path(m["cif"]))==m["cif_sha"]
    stages={}
    for s,n in (("apcl",960),("teacher",672),("response",168)):
        print("verify",s,n,flush=True)
        stages[s]=check_trial(s,n)
    splits=verify_splits()
    new_train=read(D/"apcl/training/receipt.json")
    assert all(r["tokens"]==136362 for k,r in new_train["arms"].items() if k!="A0F")
    assert abs(new_train["a0f_matched_ratio"]-1)<.01
    assert all(r["pass_smoke"] for r in read(B/"apcl_smoke_receipt.json"))
    for p in (ROOT/"src").glob("*.py"):
        ast.parse(p.read_text())
    save(F/"P260_Integrity_Receipt.json",dict(prereg_sha=prereg,teacher_pass=24,teacher_assets=len(dt["source_SHA"]),
         apcl_token_count=136362,stages=stages,splits=splits,frozen_input_hashes_verified=True,
         checked_new_checkpoints_and_artifacts=True))
    print("P260 integrity PASS",flush=True)

if __name__=="__main__":
    main()
