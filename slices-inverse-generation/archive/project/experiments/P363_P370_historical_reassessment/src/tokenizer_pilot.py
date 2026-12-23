"""One-checkpoint-per-request routing replay and real frozen CPU inference smoke."""
import csv
import hashlib
import json
import os
from collections import defaultdict
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT.parent
OLD = EX / "P159_supplementary_validation"
from dec import arm_decode, NullGuard
from fit import setup, validation
from prep import corpus

def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def digest(path):
    with Path(path).open("rb") as f:
        sha = hashlib.sha256()
        for data in iter(lambda: f.read(1024**2), b""):
            sha.update(data)
        return sha.hexdigest()

def lookup():
    files = [OLD/"P159S_Equal_Compute_BPE_Results.csv",
             OLD/"S7_final_decision/Training_Checkpoints.csv"]
    checkpoints = {}
    for file in files:
        for row in rows(file):
            if row.get("model_alias") and row.get("path") and row.get("seed"):
                checkpoints[int(row["seed"]),row["model_alias"]] = row
    return checkpoints

def replay():
    data = []
    for seed in (159501,159502):
        cohort = defaultdict(dict)
        for arm in ("E2","E1C","BWC"):
            p = OLD / f"data/screen{seed}_{arm}/per_target_metrics.csv"
            for r in rows(p):
                key = (r["target"],r["seed"],r["composition"],r["selection"])
                if arm in cohort[key]:
                    raise ValueError((key,arm))
                cohort[key][arm] = r
        for (target, paired_rng, composition, selection), items in cohort.items():
            assert set(items) == {"E2","E1C","BWC"}
            atoms = sum(int(x.split(":")[1]) for x in composition.split())
            chosen = "E2" if atoms >= 12 else "BWC"
            for policy, source in [("E2","E2"),("E1C","E1C"),("BWC","BWC"),("size_route_12",chosen)]:
                r = items[source]
                data.append(dict(panel="frozen generation endpoint replay", seed=seed,target=target,rng=paired_rng,
                                 atoms=atoms,selection=selection,policy=policy,source=source,valid=r["valid"],
                                 unique_ratio=r["unique_ratio"],joint=r["joint"],geometry=r["geometry"],
                                 joint_unique=r["joint_unique"],slots=r["slots"]))
    return data

def main():
    body = replay()
    data_path = ROOT/"P370_Tokenizer_Results.csv"
    with data_path.open("w",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(body[0]))
        w.writeheader()
        w.writerows(body)
    torch.set_num_threads(1)
    catalog = lookup()
    panel = json.loads((OLD/"manifests/fresh_screen.json").read_text())
    sample = [next(r for r in panel if len(r["atom_symbols"]) < 12),
              next(r for r in panel if len(r["atom_symbols"]) >= 12)]
    compression = json.loads((OLD/"manifests/compression.json").read_text())
    data = []
    sent = []
    for seed in (159501,159502):
        for variant in ("E2","BWC"):
            weight = catalog[seed,variant]
            if digest(weight["path"]) != weight["sha256"]:
                raise RuntimeError(f"Checkpoint identity mismatch: {variant}, {seed}")
            info = dict(weight)
            if variant == "E2":
                info.update(vocab=183,embedding_rows=512,pad_id=511,bos_id=510,kind="event",field_mode="A0")
            else:
                spans_path = compression["spans"]
                spans = json.loads(Path(spans_path).read_text())
                count = max(512,len(spans)+2)
                info.update(vocab=len(spans),embedding_rows=count,pad_id=count-1,bos_id=count-2,
                            tokenizer=compression["tokenizer"],kind="bpe",expansions=spans_path)
            generated, timings = arm_decode(variant,sample,info,NullGuard(),"cpu",f"P370_tokenizer_smoke_{seed}",draws=2)
            sent.extend(generated)
            data.extend(dict(seed=seed, weight_sha256=weight["sha256"], **t) for t in timings)
    p = ROOT/"raw/tokenizer_smoke.json"
    p.write_text(json.dumps(dict(timing=data,requests=sent,train_updates=0,
         scope="CPU smoke on prior screen goals, no new reconstruction or quality computations"),indent=2, default=lambda a:a.item()))

if __name__ == "__main__":
    main()
