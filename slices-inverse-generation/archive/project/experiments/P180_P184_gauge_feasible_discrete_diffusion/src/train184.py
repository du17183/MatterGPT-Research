"""Executable bounded pilot. Saves model, diagnostics, train time and device evidence."""
import argparse
import csv
from dataclasses import asdict
import json
import os
from pathlib import Path
import random
import time
import numpy as np
import torch
from codec184 import ROOT, sha, dump
from model184 import Spec, EventDenoiser, objective

P = ROOT / "P183_gpu_training"


def batches(nodes, graph, indices, seed, step, batch):
    g = torch.Generator().manual_seed(seed + step)
    index = indices[torch.randint(len(indices),(batch,),generator=g)]
    return (nodes[index].long().to(device), graph[index].long().to(device))


def evaluate(model, nodes, graph, choices, seed, wide):
    was_training = model.training
    model.eval()
    totals = np.zeros(5)
    random = torch.Generator(device=device).manual_seed(seed)
    with torch.no_grad():
        for group in np.array_split(choices, max(1, len(choices)//16)):
            a = nodes[group].long().to(device)
            x = graph[group].long().to(device)
            levels = torch.rand(len(a),generator=random,device=device)*.75+.25
            noise = torch.rand((len(a),model.spec.slots),generator=random,device=device)
            result = objective(model,a,x,levels,noise,wide)
            totals += [result[0].item()*len(a), *(y.item() for y in result[1:])]
    model.train(was_training)
    return dict(eval_loss=float(totals[0]/len(choices)), event_accuracy=float(totals[1]/max(1,totals[2])),
                masked_edges=int(totals[2]), status_accuracy=float(totals[3]/max(1,totals[4])))


def run(args):
    global device
    begun = time.monotonic()
    device = torch.device(args.device)
    is_gpu = device.type == "cuda"
    if is_gpu:
        if not os.environ.get("P184_GPU_UUID","").startswith("GPU-") or not (ROOT / "data/prereg.sha256").is_file():
            raise RuntimeError("approved entrypoint and prereg identities required")
        torch.cuda.init()
        assert torch.cuda.device_count() == 1
        torch.set_float32_matmul_precision("high")
    torch.set_num_threads(2)
    torch.manual_seed(args.seed)
    random.seed(args.seed)
    raw = np.load(ROOT / "data" / "graphs.npz")
    domain = json.loads((ROOT / "data/domain.json").read_text())
    assert sha(ROOT / "data" / "graphs.npz") == domain["tensor_sha"]
    spec = Spec(domain["nodes"],domain["slots"],len(domain["elements"]),domain["theoretical_bound"])
    nodes = torch.from_numpy(raw["nodes"])
    wide = args.arm == "B2"
    graph = torch.from_numpy(raw["wide" if wide else "raw"])
    indices = np.array(domain["indices"]["Train"])
    validation = np.random.default_rng(180184).choice(domain["indices"]["Validation"],256,replace=False)
    stages = [("overfit32",240,indices[:32],indices[:32]),("overfit128",320,indices[:128],indices[:128]),
              ("train",args.steps,indices,validation)]
    if not is_gpu:
        stages = [("cpu_mock",args.steps,indices[:16],indices[:16])]
    prefix = f"{args.arm}_{args.seed}_{'gpu' if is_gpu else 'cpu'}"
    config = dict(arm=args.arm,seed=args.seed,device=str(device),spec=asdict(spec),torch=torch.__version__,
                  device_name=torch.cuda.get_device_name() if is_gpu else "CPU",batch=args.batch,
                  exposure_per_train_epoch=len(indices),train_steps=args.steps,lr=.00035,precision="FP32 TF32 matmul allowed on CUDA",
                  physics_steps="NOT_RUN",uuid=os.environ.get("P184_GPU_UUID"),
                  data_sha=domain["tensor_sha"],model_sha=sha(Path(__file__).with_name("model184.py")),
                  train_sha=sha(Path(__file__)))
    dump(P / (prefix+"_config.json"),config)
    receipt = open(P / (prefix+"_training.csv"),"x",newline="")
    fields = ["stage","step","train_loss","eval_loss","event_accuracy","masked_edges","status_accuracy",
              "elapsed_s","peak_bytes","seen_examples","gradient_norm","checkpoint"]
    writer = csv.DictWriter(receipt,fields)
    writer.writeheader()
    exposed=0
    for stage, steps, choices, validate in stages:
        torch.manual_seed(args.seed)
        model = EventDenoiser(spec).to(device)
        config["params"] = sum(p.numel() for p in model.parameters())
        dump(P / (prefix+"_config.json"),config)
        optim = torch.optim.AdamW(model.parameters(),lr=config["lr"],fused=is_gpu)
        baseline = evaluate(model,nodes,graph,validate,180184,wide)
        writer.writerow(dict(stage=stage,step=0,elapsed_s=time.monotonic()-begun,**baseline))
        receipt.flush()
        for step in range(1,steps+1):
            if time.monotonic()-begun > args.seconds - 60 and is_gpu:
                raise TimeoutError("hold time budget about to exhaust")
            a,x = batches(nodes,graph,choices,args.seed,step,args.batch)
            r = torch.rand(len(a),device=device)*.96+.04
            noise = torch.rand(x.shape[:2],device=device)
            value = objective(model,a,x,r,noise,wide)[0]
            optim.zero_grad(set_to_none=True)
            value.backward()
            norm = torch.nn.utils.clip_grad_norm_(model.parameters(),1.0)
            optim.step()
            exposed+=len(a)
            log_every = 500 if stage == "train" else 80
            if step % log_every == 0 or step == steps:
                if not torch.isfinite(norm) or not torch.isfinite(value):
                    raise FloatingPointError("nonfinite loss or gradient")
                score = evaluate(model,nodes,graph,validate,180184,wide)
                path = ""
                if stage == "train" and (step in (1000,2000,4000,6000) or step == steps):
                    path = f"{prefix}_step{step}.pt"
                    torch.save(dict(spec=asdict(spec),values=model.state_dict(),config=config),P / path)
                record = dict(stage=stage,step=step,train_loss=value.item(),**score,elapsed_s=time.monotonic()-begun,
                       peak_bytes=torch.cuda.max_memory_allocated() if is_gpu else 0,seen_examples=exposed,
                       gradient_norm=norm.item(),checkpoint=path)
                writer.writerow(record)
                receipt.flush()
                print(record,flush=True)
        if stage.startswith("overfit") and not (score["eval_loss"] < baseline["eval_loss"] and
                                                 score["event_accuracy"] > baseline["event_accuracy"]):
            raise RuntimeError("small set learning gate failed")
    receipt.close()
    if is_gpu:
        torch.cuda.synchronize()
    dump(P / (prefix+"_status.json"),dict(status="PASS_TRAINING",seconds=time.monotonic()-begun,examples=exposed))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm",choices=["B1","B2"],required=True)
    parser.add_argument("--device",choices=["cpu","cuda"],required=True)
    parser.add_argument("--seed",type=int,default=18001)
    parser.add_argument("--steps",type=int,default=6000)
    parser.add_argument("--batch",type=int,default=32)
    parser.add_argument("--seconds",type=int,default=14400)
    run(parser.parse_args())
