"""Run the locked one-card training, choosing the checkpoint on synthetic validation only."""
from collections import Counter
from random import Random
from time import perf_counter

import torch

from model import Editor, encode, pack
from periodic import ROOT, Graph, read, save

CONFIG=read(ROOT/"config/protocol.json")


def sample_list(rows):
    samples=[]
    for row in rows:
        graph=Graph.parse(row["slices"])
        samples.extend((encode(row,graph,ex),ex["task"]) for ex in row["examples"])
    return samples


def batches(samples, size, seed=None):
    by_size=sorted(range(len(samples)),key=lambda i:len(samples[i][0][0][1]))
    groups=[]
    rng=Random(seed)
    batch_group=8*size
    for start in range(0,len(by_size),batch_group):
        area=by_size[start:start+batch_group]
        if seed is not None:
            rng.shuffle(area)
        groups.extend(area[j:j+size] for j in range(0,len(area),size))
    if seed is not None:
        rng.shuffle(groups)
    for group in groups:
        yield pack([samples[i][0] for i in group]),[samples[i][1] for i in group]


def chunks_to_device(chunk, device):
    return [value.to(device,non_blocking=(device.type=="cuda")) for value in chunk]


def evaluate(net,samples,device,context):
    counts=Counter()
    clock=perf_counter()
    with torch.inference_mode():
        for batch,task in batches(samples,CONFIG["batch_size"]):
            *args,y=chunks_to_device(batch,device)
            with context():
                pair,shift=net(*args)
                loss,_=net.loss(pair,shift,y)
            top,_=net.ranked(pair,shift)
            equal=top[:,0].eq(y).cpu()
            counts["loss"]+=float(loss)*len(task)
            for i,t in enumerate(task):
                counts[f"n_{t}"]+=1
                counts[f"edge_{t}"]+=int(equal[i].all())
                counts[f"endpoint_{t}"]+=int(equal[i,:2].all())
                counts[f"translation_{t}"]+=int(equal[i,2])
    counts["seconds"]=perf_counter()-clock
    return dict(counts)


def model_from_protocol():
    return Editor(width=CONFIG["width"], layers=CONFIG["layers"], heads=CONFIG["heads"])


def main():
    assert read(ROOT/"raw/cpu-validation.json")["gate"]=="PASS"
    assert torch.cuda.is_available()
    device=torch.device("cuda",0)
    assert "4090" in torch.cuda.get_device_name(device)
    torch.manual_seed(CONFIG["training_seed"])
    torch.set_num_threads(3)
    torch.backends.mha.set_fastpath_enabled(False)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    assert torch.cuda.is_bf16_supported()
    context=lambda:torch.autocast("cuda",dtype=torch.bfloat16)
    train=sample_list(read(ROOT/"data/train.json"))
    val=sample_list(read(ROOT/"data/validation.json"))
    net=model_from_protocol().to(device)
    optimizer=torch.optim.AdamW(net.parameters(),lr=CONFIG["learning_rate"],weight_decay=.01)
    save(ROOT/"raw/train-start.json",dict(device=torch.cuda.get_device_name(),framework=torch.__version__,
         mode="BF16 autocast, FP32 optimizer and classification logits",configuration=CONFIG,
         parameters=sum(p.numel() for p in net.parameters()),examples_train=len(train),examples_validation=len(val)))
    best=None
    running=perf_counter()
    history=[]
    for epoch in range(1,CONFIG["epochs"]+1):
        net.train()
        started=perf_counter()
        sums=torch.zeros(3,device=device)
        n=0
        for batch,_ in batches(train,CONFIG["batch_size"],CONFIG["training_seed"]+epoch):
            *args,y=chunks_to_device(batch,device)
            with context():
                pair,shift=net(*args)
                loss,parts=net.loss(pair,shift,y)
            if not torch.isfinite(loss):
                raise RuntimeError(f"Non-finite loss at epoch {epoch}")
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.0,error_if_nonfinite=True)
            optimizer.step()
            sums+=torch.cat((loss.detach().reshape(1),parts))*len(y)
            n+=len(y)
        net.eval()
        validated=evaluate(net,val,device,context)
        score=sum(validated[f"edge_{t}"]/validated[f"n_{t}"] for t in (1,3))/2
        line=dict(epoch=epoch,validation=validated,macro_exact_edge=score,train_examples=n,
                  train_loss_components=(sums/n).tolist(),epoch_seconds=perf_counter()-started,
                  elapsed_seconds=perf_counter()-running,peak_gpu_reserved_bytes=torch.cuda.max_memory_reserved())
        if best is None or score>best["macro_exact_edge"]:
            best=line
            path=ROOT/"data/editor-best.pt"
            temp=path.with_suffix(".tmp")
            torch.save(dict(state=net.state_dict(),epoch=epoch,config=CONFIG),temp)
            temp.replace(path)
        history.append(line)
        save(ROOT/"raw/train-curves.json",history)
        print(line,flush=True)
    save(ROOT/"raw/train-result.json",dict(status="COMPLETE",best=best,epochs=len(history),
                                          train_seconds=perf_counter()-running,
                                          peak_gpu_allocated_bytes=torch.cuda.max_memory_allocated()))


if __name__=="__main__":
    main()
