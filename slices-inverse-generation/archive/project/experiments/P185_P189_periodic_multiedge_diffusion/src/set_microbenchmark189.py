"""Wall time of isolated head computations on CPU, without model weights."""
from time import perf_counter_ns
import numpy as np
import torch
import torch.nn.functional as F
from data189 import ROOT,write_csv
from pmd189 import choose,normalized_set_nll,restrict_count

def test():
    torch.set_num_threads(1)
    g=torch.Generator().manual_seed(185189)
    result=[]
    for n in (64,256,1024):
        x=torch.randn((n,27),generator=g).requires_grad_()
        h=torch.randn((n,28),generator=g).requires_grad_()
        clean=torch.rand((n,27),generator=g)<.08
        mask=torch.rand((n,27),generator=g)<.6
        t=torch.rand((n,27),generator=g)
        c=torch.rand(n,generator=g)
        select=clean&mask
        def bce():
            F.binary_cross_entropy_with_logits(x[mask],clean[mask].float()).backward()
        def set_nll():
            z=normalized_set_nll(x,mask,select).mean()+F.cross_entropy(restrict_count(h,mask),select.sum(-1))
            z.backward()
        for name,fn in (("BCE_backward",bce),("SET_backward",set_nll),
               ("Bernoulli_sample",lambda:choose(x.detach(),h.detach(),mask,"bce",t,c)),
               ("TOPK_sample",lambda:choose(x.detach(),h.detach(),mask,"topk",t,c)),
               ("SET_exact_sample",lambda:choose(x.detach(),h.detach(),mask,"exact",t,c))):
            ns=[]
            for i in range(31):
                x.grad=h.grad=None
                now=perf_counter_ns()
                fn()
                if i>=5:
                    ns.append(perf_counter_ns()-now)
            result.append(dict(operation=name,groups=n,channels=27,threads=1,device="CPU",trials=len(ns),
                  median_ms=float(np.median(ns)/1e6),p95_ms=float(np.quantile(ns,.95)/1e6)))
    write_csv(ROOT/"P187_cardinality_conditioned_set_denoising/P187_CPU_Head_Microbenchmark.csv",result)

if __name__=="__main__":
    test()
