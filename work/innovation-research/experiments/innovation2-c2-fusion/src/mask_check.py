"""Check frozen C2 mask parity and measure GPU event time in graph replay."""
from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter

import torch

EXP=Path(__file__).resolve().parents[1]
REF=EXP.parents[3]/"slices-inverse-generation"
W8=EXP.parent/"innovation2-wave8"
sys.path[:0]=[str(W8/"src"),str(EXP.parent/"innovation2-wave5/src")]
from grammar_snapshot import install
from fused_mask import fuse

snapshot=W8/"config/c2-snapshot.json"
install(EXP.parents[1],REF,snapshot,lambda _:False)
from device_graph import DeviceLoop
from constraints import Grammar


class MaskState:
    def __init__(self,batch):
        g=Grammar(json.loads(snapshot.read_bytes())["stoi"])
        self.d=type("Decoder",(),{"g":g})()
        def tensor(data,dtype=None):
            return torch.as_tensor(data,device="cuda",dtype=dtype)
        self.eos=g.stoi["<"]
        self.phase=tensor([0]*batch)
        self.atom_count=tensor([1])
        self.fst=tensor([0]*batch)
        self.snd=tensor([0]*batch)
        self.count=tensor([1])
        ids=[g.stoi[str(i)] for i in range(len(g.indices))]
        self.nodes=tensor(list(range(len(ids))))
        self.index_ids=tensor(ids)
        self.images=tensor(sorted(g.stoi[x] for x in g.labels))
        self.cover=tensor([[False]*len(ids)]*batch,torch.bool)
        self.mask_register=tensor([[False]*len(g.stoi)]*batch,torch.bool)

    legal_mask=DeviceLoop.legal_mask
    lower=staticmethod(DeviceLoop.lower)


def replay_ms(fn, interval=64):
    stream=torch.cuda.Stream()
    stream.wait_stream(torch.cuda.current_stream())
    with torch.cuda.stream(stream):
        for _ in range(4):
            fn()
    stream.synchronize()
    graph=torch.cuda.CUDAGraph()
    with torch.cuda.graph(graph,stream=stream):
        for _ in range(interval):
            fn()
    start,end=(torch.cuda.Event(enable_timing=True) for _ in range(2))
    start.record()
    for _ in range(80):
        graph.replay()
    end.record()
    end.synchronize()
    return start.elapsed_time(end)/(80*interval)


def main():
    torch.set_num_threads(1)
    torch.manual_seed(9011062)
    ref=MaskState(96)
    init=perf_counter()
    candidate=fuse(MaskState)(96)
    torch.cuda.synchronize()
    cold=perf_counter()-init
    distribution=Counter()
    for i in range(384):
        b,n=ref.cover.shape
        count=i%n+1
        ref.atom_count.fill_(count)
        ref.count.fill_(i+32)
        ref.phase.random_(0,3)
        ref.fst.random_(0,count)
        ref.snd.random_(0,count)
        ref.cover.copy_((torch.rand((b,n),device="cuda")<.55)&(ref.nodes[None,:]<count))
        for name in ("phase","count","atom_count","fst","snd","cover"):
            getattr(candidate,name).copy_(getattr(ref,name))
        a=ref.legal_mask()
        c=candidate.legal_mask()
        assert torch.equal(a,c),(i,(a!=c).sum().item())
        distribution.update(a.sum(dim=-1).tolist())
    baseline=MaskState(3)
    proposed=fuse(MaskState)(3)
    base_ms,fused_ms=replay_ms(baseline.legal_mask),replay_ms(proposed.legal_mask)
    assert max(distribution)<=max(len(ref.d.g.indices)+1,len(ref.d.g.labels))
    info=dict(device=torch.cuda.get_device_name(),equal=True,checks=sum(distribution.values()),
        support_sizes=distribution,baseline_gpu_us=1000*base_ms,fused_gpu_us=1000*fused_ms,
        mask_kernel_speedup=base_ms/fused_ms,first_use_s=cold)
    print(json.dumps(info,indent=2))
    (EXP/"raw/mask-check.json").write_text(json.dumps(info,indent=2)+"\n")


if __name__=="__main__":
    main()
