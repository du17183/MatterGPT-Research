"""Reproduce the frozen I16 trained models exactly without rewriting the source."""
import csv
import json
from pathlib import Path
import torch
import invariant_pilot as older
from campaign import sha, dump, load

ROOT=Path(__file__).resolve().parents[1]
H=ROOT.parent/"P225_P246_twenty_algorithm_discovery"
A=ROOT/"P247_i16_reproduction_and_prefix_audit"

def run():
    sources={line.strip().split("  ",1)[1]:line.strip().split()[0] for line in
             (H/"P246_final_decision/SHA256SUMS").read_text().splitlines()}
    names=["src/invariant_pilot.py","src/screen.py","P225_shared_audit/training_schedule.json",
           "P225_shared_audit/i16_exploratory_addendum.md","data/discovery/generation_receipt.json",
           "data/discovery/per_target.csv","data/discovery/raw.jsonl",
           "data/i16/discovery/raw.jsonl","data/i16/discovery/per_target.csv","data/i16/training/receipt.json",
           "data/i16/discovery/statistics.json","data/i16/discovery/evaluation/work/endpoint_records.json",
           "data/discovery/evaluation/work/endpoint_records.json","data/training/B3.pt"]
    names.extend(f"data/i16/training/{arm}{suffix}" for arm in ("I16","I16_null")
                 for suffix in (".pt","_aux.pt","_learning.csv"))
    for p in names:
        assert sha(H/p)==sources["./"+p],p
    older.D=ROOT/"data/i16_replay"
    older.train()
    def equal_tensors(p,q):
        old=torch.load(p,map_location="cpu",weights_only=True)
        new=torch.load(q,map_location="cpu",weights_only=True)
        return old.keys()==new.keys() and all(torch.equal(old[k],new[k]) for k in old)
    all_matches={}
    for arm in ("I16","I16_null"):
        for suffix in (".pt","_aux.pt","_learning.csv"):
            f1=H/"data/i16/training"/(arm+suffix)
            f2=older.D/"training"/(arm+suffix)
            exact=sha(f1)==sha(f2)
            equivalent=equal_tensors(f1,f2) if suffix.endswith(".pt") else f1.read_bytes()==f2.read_bytes()
            all_matches[arm+suffix]=dict(exact_files=exact,equivalent=equivalent,
                original_sha=sha(f1),replay_sha=sha(f2))
    effects=load(H/"data/i16/discovery/statistics.json")
    tf=H/"data/i16/discovery/per_target.csv"
    with tf.open() as f:
        rows=list(csv.DictReader(f))
    rates={}
    for arm in ("I16","I16_null"):
        chosen=[r for r in rows if r["arm"]==arm]
        rates[arm]=sum(int(r["unique"]) for r in chosen)/sum(int(r["n"]) for r in chosen)
    assert abs(rates["I16"]-rates["I16_null"]-effects["comparisons"]["I16-I16_null"]["unique"]["diff"])<1e-12
    dump(A/"i16_replay_receipt.json",dict(fully_reproduced=all(x["equivalent"] for x in all_matches.values()),
        files=all_matches,historical_inputs={p:sources["./"+p] for p in names},unique_rates=rates,
        historical_empirical=effects["comparisons"],old_generation=192,new_generation=0,
        statement="Reran 128 updates per original I16 and null, recomputed original endpoint contrast, no replay generation"))
if __name__=="__main__":
    run()
