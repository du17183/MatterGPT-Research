"""Single-seed paired CPU training with a shared update and model-selection contract."""
import argparse
import json
import time

import numpy as np
import torch

from data122 import ROOT, jsonlines, save, source_sha
from model122 import ARMS, Network, cell_unpack, dataset, loss, torus

SEED=12201
STEPS=(140,280,420)
BATCH=24


def choose(b, ind):
    return {k:v[ind] for k,v in b.items()}


def cell_distance(a,b):
    # λ(Gpred,Gref) from the singular values of Hy^{-1} Hpred.
    hx=cell_unpack(a).double()
    hy=cell_unpack(b).double()
    s=torch.linalg.svdvals(torch.linalg.solve_triangular(hy,hx,upper=False))
    return 2*s.log().square().mean(-1).sqrt()


@torch.inference_mode()
def validate(model, d):
    f,c=model(d)
    position=(torus(f-d["y"]).square().mean(-1)*d["mask"]).sum(-1)/d["mask"].sum(-1)
    cd=cell_distance(c,d["hy"])
    return float(position.sqrt().mean()+.20*cd.mean())


@torch.inference_mode()
def test_output(model, d, rows, name):
    start=time.perf_counter()
    f,c=model(d)
    h=cell_unpack(c)
    batch_s=time.perf_counter()-start
    est=[]
    for j,r in enumerate(rows):
        length=len(r["symbols"])
        began=time.perf_counter()
        ff,hh=model({k:v[j:j+1] for k,v in d.items()})
        hh=cell_unpack(hh)
        wall=time.perf_counter()-began
        assert (ff[0,:length]-f[j,:length]).abs().max()<1e-5
        assert torch.allclose(hh[0],h[j],rtol=1e-5,atol=1e-5)
        est.append(dict(id=r["id"],arm=name,baseline="neural",F=(f[j,:length]+d["origin"][j]).tolist(),
                       H=h[j].tolist(),model_s=wall))
    return est,batch_s


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",default="train_001")
    args=parser.parse_args()
    out=ROOT/"data"/args.out
    out.mkdir()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    meta=json.loads((ROOT/"data/admission_summary.json").read_text())
    raw_file=ROOT/"data/aligned.jsonl"
    if not meta["evaluable"] or meta["aligned_sha"]!=source_sha(raw_file):
        raise SystemExit("admission identity or sample count failed")
    rows=jsonlines(raw_file)
    folds={name:[r for r in rows if r["fold"]==name] for name in ("train","calibration","test")}
    d={name:dataset(records) for name,records in folds.items()}
    cell_center=d["train"]["hy"].mean(dim=0)
    rng=np.random.default_rng(SEED)
    orders=[torch.from_numpy(rng.choice(len(folds["train"]),BATCH,replace=False)) for _ in range(STEPS[-1])]
    assert len({tuple(x.tolist()) for x in orders})==len(orders)
    save(out/"config.json",dict(seed=SEED,checkpoints=STEPS,batch=BATCH,lr=.001,weight_decay=.0001,
        widths=[40,40],threads=1,dtype="float32",calibration_only=True,data_sha=meta["aligned_sha"],
        fold_size={k:len(x) for k,x in folds.items()},gpu_h=0))
    runtime={}
    tick0=time.perf_counter()
    with (out/"predictions.jsonl").open("x") as evidence:
        for name in ARMS:
            torch.manual_seed(SEED)
            model=Network(name,cell_center)
            optimizer=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.0001)
            fit=time.perf_counter()
            best=(float("inf"),None)
            history=[]
            for i, order in enumerate(orders,start=1):
                b=choose(d["train"],order)
                f,h=model(b)
                z=loss(f,h,b)
                if not torch.isfinite(z):
                    raise RuntimeError(f"{name} nonfinite objective at {i}")
                optimizer.zero_grad(set_to_none=True);z.backward()
                g=torch.nn.utils.clip_grad_norm_(model.parameters(),2.)
                if not torch.isfinite(g):
                    raise RuntimeError(f"{name} nonfinite gradient at {i}")
                optimizer.step()
                if i in STEPS:
                    v=validate(model,d["calibration"])
                    history.append(dict(step=i,train_batch_loss=float(z.detach()),calibration_score=v))
                    if v<best[0]:
                        best=(v,{k:v.detach().clone() for k,v in model.state_dict().items()})
                        best_step=i
            train_s=time.perf_counter()-fit
            model.load_state_dict(best[1])
            model.eval()
            torch.save(model.state_dict(),out/(name+".pt"))
            rows_out,batch_s=test_output(model,d["test"],folds["test"],name)
            for r in rows_out:evidence.write(json.dumps(r,allow_nan=False)+"\n")
            evidence.flush()
            runtime[name]=dict(parameters=sum(x.numel() for x in model.parameters()),train_s=train_s,
                  batch_inference_s=batch_s,selected_step=best_step,
                  model_s=float(np.median([r["model_s"] for r in rows_out])),history=history)
            print(name,runtime[name],flush=True)
    save(out/"runtime.json",dict(arms=runtime,train_and_inference_wall_s=time.perf_counter()-tick0,gpu_h=0))

if __name__=="__main__":
    main()
