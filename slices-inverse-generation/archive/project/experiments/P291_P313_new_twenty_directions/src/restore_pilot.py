"""Real CPU frozen-KV interruption and resume with original functional kernels."""
from collections import defaultdict
from io import BytesIO
import numpy as np
import torch
from time import perf_counter_ns
from model_pilots import traces, emit
from lab268 import CP,ar,conditions,new_state,C2,TOKENS,WINDOW,Masks
from kv_cache_compaction import SlotKV

class Probe:
    def __init__(self, model, p, sym, seed, init=True):
        self.kv=SlotKV(model,1)
        self.rng=torch.Generator(device="cpu").manual_seed(int(seed))
        self.state=new_state()
        self.m=Masks(C2)
        self.pos=0
        if init:self.kv.prefill([0],p,sym)
    def next_given(self,known):
        pos=self.pos
        if pos:self.state.append(TOKENS[known])
        raw=self.kv.decode([0],[pos],torch.tensor([[known]]))[0,0]
        s=self.m.allowed_ids(self.state,WINDOW-pos)
        assert len(s)>0
        order=torch.tensor(s)
        p=raw[order].double().softmax(0)
        sample=order[torch.multinomial(p,1,generator=self.rng)]
        self.pos+=1
        return raw.clone(),tuple(s),int(sample)
    def bytes_at(self,context):
        payload=dict(pos=self.pos,context=context,rng=self.rng.get_state(),
            kv={k:tuple(t[:,:,:self.pos+1,:].clone() for t in pair) for k,pair in self.kv.storage.items()})
        s=BytesIO()
        torch.save(payload,s)
        return s.getvalue()
    def load(self,blob):
        p=torch.load(BytesIO(blob),weights_only=True,map_location="cpu")
        self.pos=int(p["pos"])
        for tok in p["context"][1:]:self.state.append(TOKENS[tok])
        self.rng.set_state(p["rng"])
        for k,entry in p["kv"].items():
            vals=[]
            for t in entry:
                a=torch.zeros((1,t.shape[1],WINDOW+1,t.shape[3]),dtype=t.dtype)
                a[:,:,:t.shape[2],:]=t
                vals.append(a)
            self.kv.storage[k]=tuple(vals)

@torch.inference_mode()
def run():
    torch.set_num_threads(2)
    model=ar.load(CP,"cpu")
    props,_=conditions()
    rows=[]
    for cohort in ("dev","val","disc"):
        panel=defaultdict(list)
        for r in traces(cohort):panel[r["target"]].append(r)
        for target,rr in sorted(panel.items())[:6]:
            row=min(rr,key=lambda r:r["draw"])
            tokens=[ar.BOS,*row["tokens"]]
            p=torch.from_numpy((np.array([row["condition"]])-props["loc"])/props["scale"]).float()
            sym=p.new_zeros((1,7))
            point=min(64,len(tokens)//2)
            anchor=point-point%16
            if anchor==point:anchor-=8
            if not 0<anchor<point:continue
            kw=dict(model=model,p=p,sym=sym,seed=row["seed"])
            ref=Probe(**kw)
            for t in tokens[:anchor]:ref.next_given(t)
            t0=perf_counter_ns()
            small=ref.bytes_at(tokens[:anchor])
            ck_ns=perf_counter_ns()-t0
            for t in tokens[anchor:point]:ref.next_given(t)
            t0=perf_counter_ns()
            full=ref.bytes_at(tokens[:point])
            full_save=perf_counter_ns()-t0
            exp=[ref.next_given(t) for t in tokens[point:point+6]]
            for method in ("from_bos","full_kv","interval_kv"):
                t0=perf_counter_ns()
                probe=Probe(**kw,init=(method=="from_bos"))
                n_recomputed=0
                if method=="full_kv":probe.load(full)
                elif method=="interval_kv":
                    probe.load(small)
                    for t in tokens[anchor:point]:probe.next_given(t);n_recomputed+=1
                else:
                    for t in tokens[:point]:probe.next_given(t);n_recomputed+=1
                recovery=perf_counter_ns()-t0
                repeat=[probe.next_given(t) for t in tokens[point:point+6]]
                bitwise=not any(not torch.equal(a[0],b[0]) for a,b in zip(exp,repeat,strict=True))
                same=all(a[1:]==b[1:] for a,b in zip(exp,repeat,strict=True))
                assert bitwise and same and torch.equal(ref.rng.get_state(),probe.rng.get_state())
                rows.append(dict(cohort=cohort,target=target,method=method,interrupt=point,anchor=anchor,restored=len(exp),
                  recomputed=n_recomputed,restore_ns=recovery,save_ns={"full_kv":full_save,"interval_kv":ck_ns}.get(method,0),
                  bytes={"full_kv":len(full),"interval_kv":len(small)}.get(method,0),bitwise=True,rng=True,
                  scope="real P195 CPU SlotKV+Torch RNG, six observed continuation positions"))
    emit(12,rows,"live_restore_cpu.csv")
if __name__=="__main__":run()
