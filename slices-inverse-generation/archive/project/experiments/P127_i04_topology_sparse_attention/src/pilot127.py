"""I04 exact two-hop attention with a dense matched control."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from pathlib import Path
import sys

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
P125 = ROOT.parent/"P125_i02_multiedge_neural_learning"
sys.path.insert(0, str(P125/"src"))
from model125 import Net, pack, batch, loss
from prep125 import init_worker, certify, roster, digest, append, journal
from train125 import SEED, UPDATES, fit
from evaluate125 import evaluate_panel, gates


def pack_sparse(r, local):
    p = pack(r, False)
    n = len(p["z"])
    x = np.zeros((n, n, p["v"].shape[-1]))
    x[p["e"][0], p["e"][1]] = p["v"]
    a = np.eye(n, dtype=int)
    a[p["e"][0], p["e"][1]] = 1
    e = np.stack(np.where(a@a > 0 if local else np.ones_like(a)), axis=0)
    p["e"] = e
    p["v"] = x[e[0], e[1]]
    p["w"] = np.ones(e.shape[1])
    return p


class Attention(Net):
    def __init__(self, center, attention=True):
        super().__init__(center, attention=True)


def smoke():
    sy = ["Na"]*5
    h = (np.eye(3)*5).tolist()
    f = np.array([[.1,.2,.4],[.6,.3,.7],[.2,.9,.8],[.9,.4,.3],[.5,.5,.5]])
    r = dict(symbols=sy, H0=h, HY=h, F0=f, Y=f+.001,
             edges=[(i,i+1,[0,0,0]) for i in range(3)])
    dense = pack_sparse(r, False)
    sparse = pack_sparse(r, True)
    edges = set(map(tuple, sparse["e"].T))
    assert {(0,2), (2,0), (4,4)} <= edges
    assert not edges & {(0,3), (3,0), (4,1), (1,4)}
    assert dense["e"].shape == (2, 25) and dense["v"].shape[-1] == sparse["v"].shape[-1]
    torch.manual_seed(SEED)
    models = [Attention(torch.zeros(6)), Attention(torch.zeros(6))]
    models[1].load_state_dict(models[0].state_dict())
    assert all(torch.equal(a,b) for a,b in zip(models[0].parameters(), models[1].parameters(), strict=True))
    for model, p in zip(models, (dense,sparse), strict=True):
        b = batch([p, p])
        assert torch.equal(b["g"][b["e"][0]], b["g"][b["e"][1]])
        d, c = model(b)
        loss(d, c, b).backward()
        assert all(x.grad is not None and x.grad.isfinite().all() for x in model.parameters())
    print("I04 CPU topology/terminal/batch/gradient smoke PASS", flush=True)


def nonoverlap_panel():
    with (P125/"data/roster_audit.csv").open() as f:
        census = list(csv.DictReader(f))
    focus = [m for m in census if m["status"] == "SELECTED"]
    exposed = {m["comp"] for m in focus}
    e2_used = {m["e2"] for m in focus}
    bins = defaultdict(list)
    for m in census:
        if m["status"] == "AVAILABLE" and m["comp"] not in exposed and m["e2"] not in e2_used:
            bins[m["bucket"]].append(m)
    chosen = [m for b in sorted(bins) for m in sorted(bins[b], key=lambda m: digest("P127.test|" + m["e2"]))[:32]]
    assert len(chosen) == len({m["e2"] for m in chosen}) == 128
    with (ROOT/"data/panel.tsv").open("x") as f:
        writer = csv.DictWriter(f, chosen[0].keys(), delimiter="\t")
        writer.writeheader()
        writer.writerows(chosen)
    (ROOT/"manifests/panel.sha256").write_text(digest((ROOT/"data/panel.tsv").read_bytes())+"  data/panel.tsv\n")
    full, _ = roster()
    origin = {(r["id"], r["raw_sha"]): r for r in full}
    tasks = []
    for m in chosen:
        r = origin[m["id"], m["raw_sha"]]
        assert r["label_sha"] == m["cif_sha"]
        tasks.append((m | {"fold": "test"},r))
    out = []
    with (ROOT/"data/admission.jsonl").open("x", buffering=1) as f, \
         ProcessPoolExecutor(max_workers=10, initializer=init_worker) as pool:
        for trace, r in pool.map(certify, tasks, chunksize=2):
            append(f, trace)
            if r is not None:
                out.append(r)
    with (ROOT/"data/test.jsonl").open("x") as f:
        for r in out:
            append(f, r)
    print("I04 certified", len(out), "of", len(chosen), flush=True)
    return out


def main():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    smoke()
    test = nonoverlap_panel()
    assert len(test) >= 96, "insufficient independent test pairs"
    old = journal(P125/"data/pairs.jsonl")
    for k in ("e2", "composition", "cif_sha", "raw_sha"):
        assert not {x[k] for x in old} & {x[k] for x in test}
    rows = {k: sorted([r for r in old if r["fold"] == k], key=lambda x: x["id"])
            for k in ("train", "calibration")}
    rows["test"] = sorted(test, key=lambda x: x["id"])
    center = torch.tensor(np.stack([pack_sparse(r, False)["c"] for r in rows["train"]]).mean(0), dtype=torch.float32)
    order = np.random.default_rng(SEED).integers(len(rows["train"]), size=(UPDATES,16))
    for a in ("B0","B1"):
        fit(a,rows,order,center,pack_row=pack_sparse,make_model=Attention,root=ROOT)
    p = [r for a in ("B0","B1") for r in journal(ROOT/"data"/f"{a}_predictions.jsonl")]
    y = evaluate_panel(rows["test"],p,ROOT/"data/evaluation")
    y["gate"] = gates(y)
    with (ROOT/"data/result.json").open("x") as f:
        json.dump(y,f,indent=2,allow_nan=False)
    print(y["gate"])


if __name__ == "__main__":
    main()
