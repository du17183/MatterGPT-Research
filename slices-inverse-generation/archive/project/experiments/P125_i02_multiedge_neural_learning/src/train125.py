"""Paired single-seed fixed-update residual learning."""
from collections import Counter
from pathlib import Path
import argparse
import json
import time

import numpy as np
from scipy.linalg import eigvalsh
import torch

from model125 import Net, batch, cell, loss, pack
from prep125 import DATA, ROOT, append, digest, journal, translation_residual

SEED = 12501
UPDATES = 600
CHECK_STEPS = (200, 400, 600)


def rms(f, y):
    return float(np.square(translation_residual(f-y)).mean()**.5)


def spd_error(h, hy):
    return float(np.square(np.log(eigvalsh(h@h.T, hy@hy.T))).mean()**.5)


def predict(model, packed, rows):
    predictions = []
    model.eval()
    with torch.inference_mode():
        for p, y in zip(packed, rows, strict=True):
            start = time.perf_counter()
            d, c = model(batch([p]))
            h = cell(c)[0].numpy()
            f = np.asarray(y["F0"]) + d.numpy()
            elapsed = time.perf_counter()-start
            predictions.append(dict(id=y["id"], F=f.tolist(), H=h.tolist(), model_s=elapsed))
    return predictions


def select_score(predictions, rows):
    metrics = []
    for result, r in zip(predictions, rows, strict=True):
        f, h = np.asarray(result["F"]), np.asarray(result["H"])
        metrics.append((rms(f, np.asarray(r["Y"])), spd_error(h, np.asarray(r["HY"]))))
    a, b = np.mean(metrics, axis=0)
    return float(a + .2*b)


class LinearFlops:
    """Count runtime Linear MAC FLOPs and their weight/input gradient matmuls."""
    def __init__(self, model):
        self.forward = self.backward = 0
        self.hooks = [m.register_forward_hook(self.observe) for m in model.modules()
                      if isinstance(m, torch.nn.Linear)]

    def observe(self, module, inputs, output):
        x = inputs[0]
        f = 2 * output.numel() * module.in_features
        self.forward += f
        self.backward += f * (1+int(x.requires_grad))

    def take(self):
        result = (self.forward, self.backward)
        self.forward = self.backward = 0
        return result

    def close(self):
        for handle in self.hooks:
            handle.remove()


def fit(arm, rows, order, center, pack_row=pack, make_model=Net, root=ROOT):
    train, cal, test = (rows[k] for k in ("train", "calibration", "test"))
    full = arm in ("B1", "B3")
    t0 = time.perf_counter()
    tr = [pack_row(q, full) for q in train]
    ca = [pack_row(q, full) for q in cal]
    data_seconds = time.perf_counter()-t0
    torch.manual_seed(SEED)
    model = make_model(center, attention=arm in ("B2", "B3"))
    param = sum(p.numel() for p in model.parameters())
    initial = digest(b"".join(p.detach().numpy().tobytes() for p in model.parameters()))
    optimizer = torch.optim.AdamW(model.parameters(), lr=.0015, weight_decay=.01)
    best = (float("inf"), 0)
    steps = []
    nodes = edges = fw = bw = update_seconds = 0
    meter = LinearFlops(model)
    fpath = root/"checkpoints"/(arm+".pt")
    if fpath.exists():
        raise FileExistsError(fpath)
    t0 = time.perf_counter()
    for step, ids in enumerate(order, 1):
        tick = time.perf_counter()
        b = batch([tr[i] for i in ids])
        nodes += len(b["z"])
        edges += len(b["w"])
        model.train()
        optimizer.zero_grad(set_to_none=True)
        d, c = model(b)
        value = loss(d, c, b)
        if not torch.isfinite(value):
            raise ValueError(f"{arm} nonfinite loss at step {step}")
        value.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        optimizer.step()
        f, g = meter.take()
        fw += f
        bw += g
        update_seconds += time.perf_counter()-tick
        if step in CHECK_STEPS:
            cal_score = select_score(predict(model, ca, cal), cal)
            meter.take()
            steps.append(dict(step=step, train_loss=float(value.detach()), cal_score=cal_score,
                              elapsed_s=time.perf_counter()-t0))
            print(arm, steps[-1], flush=True)
            if cal_score < best[0]:
                torch.save(model.state_dict(), fpath)
                best = (cal_score, step)
    elapsed = time.perf_counter()-t0
    meter.close()
    print(arm, "checkpoint locked", best, flush=True)
    model.load_state_dict(torch.load(fpath, map_location="cpu", weights_only=True))
    out = predict(model, [pack_row(r, full) for r in test], test)
    with (root/"data"/f"{arm}_predictions.jsonl").open("x") as f:
        for row in out:
            append(f, row | dict(arm=arm))
    log = dict(arm=arm, training_seed=SEED, count=param, init_parameter_sha=initial, nodes=nodes, directed_rows=edges,
               train_groups=len(train), calibration_groups=len(cal), steps=steps, selected=best[1],
               checkpoint_sha=digest(fpath.read_bytes()), training_wall_s=elapsed, batch_update_wall_s=update_seconds,
               data_pack_s=data_seconds, linear_forward_flops=fw, linear_backward_flops=bw, gpu_h=0)
    with (root/"data"/f"{arm}_training.json").open("x") as f:
        json.dump(log, f, indent=2, allow_nan=False)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("arms", nargs="+", choices=["B0", "B1", "B2", "B3"])
    args = cli.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    raw = journal(DATA/"pairs.jsonl")
    rows = {k: sorted([r for r in raw if r["fold"] == k], key=lambda x: x["id"])
            for k in ("train", "calibration", "test")}
    assert len(rows["test"]) >= 96
    counts = Counter(r["fold"] for r in raw)
    print("Frozen train/calibration/test", counts, flush=True)
    center = torch.tensor(np.stack([pack(r, False)["c"] for r in rows["train"]]).mean(0), dtype=torch.float32)
    rng = np.random.default_rng(SEED)
    order = rng.integers(len(rows["train"]), size=(UPDATES, 16))
    for arm in args.arms:
        fit(arm, rows, order, center)


if __name__ == "__main__":
    main()
