"""Exact output capacity and permutation smoke for the set model."""
from collections import defaultdict
from itertools import combinations
from time import perf_counter

import numpy as np
import torch
from torch import nn

from shared import arm,DATA,load_gzip,dump,csv_write
from static import compare,operational,features,immutable_discovery


class SetScore(nn.Module):
    """Research-only scoring interface, no fitted training state."""
    def __init__(self,width=24,mode="attention"):
        super().__init__()
        self.mode=mode
        self.encoder=nn.Linear(8,width)
        self.shared=nn.Linear(width,width)
        self.mha=nn.MultiheadAttention(width,4,batch_first=True)
        self.value=nn.Sequential(nn.Linear(width*2,width),nn.GELU(),nn.Linear(width,1))

    def forward(self, x, combo):
        y=self.encoder(x).gelu() if hasattr(torch.Tensor,"gelu") else nn.functional.gelu(self.encoder(x))
        if self.mode=="attention":
            z=self.mha(y,y,y,need_weights=False)[0]
        elif self.mode=="deep_sets":
            view=self.shared(y).mean(1,keepdim=True)
            z=view.expand_as(y)
        elif self.mode=="pointwise":
            z=self.shared(y)
        else:
            raise ValueError(self.mode)
        features=y+z
        selected=features[:,combo].mean(dim=2)
        return self.value(torch.cat((selected,features.mean(1,keepdim=True).expand_as(selected)),-1)).squeeze(-1)


def main():
    st=perf_counter()
    torch.set_num_threads(1)
    torch.manual_seed(13511)
    picks=torch.from_numpy(np.array(list(combinations(range(8),3))))
    x=torch.randn(3,8,8)
    order=torch.tensor([5,2,4,0,3,7,6,1])
    inverse=order.argsort()
    tests=[]
    for k in ("pointwise","deep_sets","attention"):
        m=SetScore(mode=k).eval()
        with torch.inference_mode():
            a=m(x,picks)
            b=m(x[:,order],inverse[picks])
        torch.testing.assert_close(a,b,atol=2e-7,rtol=1e-6)
        tests.append(dict(architecture=k,combination_order_error=float((a-b).abs().max()),params=sum(p.numel() for p in m.parameters()),
                          checkpoint="NOT_TRAINED"))
    pools=load_gzip(DATA/"authenticated_pools.jsonl.gz")
    rows=[]
    tape=[]
    for p in immutable_discovery(pools):
        t=features(p)
        d4=operational(p,"B01",t)
        rows.append(d4)
        by_class={}
        for i,r in enumerate(p["rows"]):
            if r["valid"] and r["e3"] is not None:by_class.setdefault(r["e3"],i)
        ix=list(by_class.values())[:3]
        slots=ix+[i for i in range(8) if i not in ix][:3-len(ix)]
        u=operational(p,"UNCONSTRAINED_E3_UPPER",t,forced=slots)
        rows.append(u)
        assert u["unique_ratio"]==min(len(by_class),3)/3
        tape.append(dict(pool=p["pool_id"],target=p["target_id"],seed=p["seed"],unique_classes_in_pool=len(by_class),
                   selected_D4=d4["unique_ratio"],unconstrained_oracle=u["unique_ratio"]))
    dif=compare(rows,"UNCONSTRAINED_E3_UPPER","B01")
    limit=dif["metrics"]["unique_ratio"]
    g=bool(limit["delta"]>=.03)
    # The actual caller only permits training when the transparent ceiling is above the system SESOI.
    if g:
        status="CONDITIONAL GO"
        reason="整池 E3 上限容许实际增量，仍需分离监督与评估"
    else:
        status="STOP"
        reason="即使直接知道整池 E3 真值且删除全部质量约束，唯一率提升上限仍小于 3pp"
    csv_write(arm(406)/"set_model_smoke.csv",tests)
    csv_write(arm(406)/"uniqueness_capacity_by_pool.csv",tape)
    dump(arm(406)/"result.json",dict(direction=406,status=status,gate1=False,gate2=False,training="NOT_RUN",n=len(tape),
        reason=reason,permutation_smoke=tests,capacity=dif,
        absolute_system_ceiling_for_new_generators=1-limit["right"],wall_s=perf_counter()-st))
    print("capacity gap",limit,"all-gen upper",1-limit["right"],flush=True)


if __name__=="__main__":
    main()
