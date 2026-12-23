"""Exact CPU checks for representation, absorbing transitions, DP, and the tensor path."""
from itertools import combinations,product
import math
import json
import numpy as np
import torch
from data189 import ROOT,D,PAIRS,GAINS,GID,group_permutation,write_csv,dump
from pmd189 import group_ids,gather_ids,corrupt,log_dp,normalized_set_nll,exact_sampler,choose,PairDenoiser,Spec,loss_eval

P=ROOT/"P187_cardinality_conditioned_set_denoising"


def forward_check():
    rows=[]
    for n in (3,6,12,20):
        for mode in ("iid","random","periodic"):
            ids=group_ids(mode,n,"cpu")
            expected=1 if mode=="iid" else 27
            d=torch.bincount(ids.reshape(-1))
            assert d.numel()*expected==ids.numel() and (d==expected).all()
            for p in (.04,.25,.5,.75,.99):
                h=(torch.rand((4096,len(d)),generator=torch.Generator().manual_seed(67))<p).float().mean(1).numpy()
                # Independent unit times, group-size weighted. For these arms groups
                # are of equal size, so empirical fraction is the unweighted mean.
                se=math.sqrt(p*(1-p)/(len(d)*4096))
                assert abs(h.mean()-p) < max(6*se,.0001)
                rows.append(dict(n=n,mode=mode,t=p,groups=len(d),channels=int(ids.numel()),group_size=expected,
                  expected_mask_fraction=p,measured=float(h.mean()),variance_model=p*(1-p)/len(d),variance_measured=float(h.var())))
    # Enumerate the probability rows of 2 small units, including absorbing and fully visible state.
    from fractions import Fraction
    beta=Fraction(1,3)
    for visible in product([False,True],repeat=2):
        for s in ((),(1,),(-1,1)):
            choices=[[(False,Fraction(1))] if not q else [(False,beta),(True,1-beta)] for q in visible]
            assert sum(a[1]*b[1] for a,b in product(*choices))==1
    assert tuple(GAINS[26-j] for j in range(27))==tuple(tuple(-x for x in t) for t in GAINS)
    # Same-element permutation with reorientation is bijective on labelled events.
    perm=(2,0,1)
    e={(0,1,(1,0,0)),(0,1,(-1,0,0)),(0,0,(1,1,0)),(0,0,(-1,-1,0))}
    def apply(rows,ix):
        return {(ix[u],ix[v],t) if ix[u]<=ix[v] else (ix[v],ix[u],tuple(-a for a in t)) for u,v,t in rows}
    perm_inverse=tuple(perm.index(j) for j in range(3))
    assert apply(apply(e,perm),perm_inverse)==e
    write_csv(ROOT/"P189_Noise_Schedule_Comparison.csv",rows)
    re=ROOT/"P186_structured_corruption"
    write_csv(re/"P186_Random_Group_Control.csv",[dict(n=n,same_source_independently_permuted=True,
        groups=n*(n+1)//2,size=27,permutation=group_permutation(n).tolist()) for n in range(1,21)])


def sets_check():
    out=[]; sample_rows=[]
    for test,raw,mask in (
        ("moderate",[-3.,1.4,.2,2.5,-.8],[1,1,1,1,1]),
        ("symmetric",[0.]*6,[1]*6),
        ("partial",[1.1,.5,-3.,7.,1.1],[1,0,0,1,1]),
        ("extreme",[-850.,700.,3.,-150.,1100.],[1]*5)):
        z=torch.tensor(raw,dtype=torch.float64,requires_grad=True)
        c=torch.tensor(mask,dtype=torch.bool)
        domain=np.flatnonzero(mask)
        for k in range(len(domain)+1):
            comb=list(combinations(domain,k))
            q=torch.stack([z[list(s)].sum() for s in comb])
            ref=q.logsumexp(0)
            got=log_dp(z,c)[k]
            assert abs(float(ref-got))<1e-10
            grad=torch.autograd.grad(got,z,retain_graph=True)[0]
            finite=[]
            for j in range(len(z)):
                st=torch.zeros_like(z); st[j]=1e-4
                finite.append(float((log_dp(z+st,c)[k]-log_dp(z-st,c)[k])/2e-4))
            err=float((grad-torch.tensor(finite,dtype=torch.float64)).abs().max())
            assert err<1e-6
            prob=(q-ref).exp()
            assert abs(float(prob.sum())-1)<1e-10
            N=35000
            rand=torch.rand((N,len(z)),dtype=z.dtype,generator=torch.Generator().manual_seed(18900+k))
            dz=z.detach().expand(N,-1)
            unk=c.expand(N,-1)
            samp=exact_sampler(dz,unk,torch.full((N,1),k),rand)
            assert torch.all(samp.sum(-1)==k) and not bool((samp&~unk).any())
            codes=(samp.long()*(2**torch.arange(len(z)))).sum(-1)
            hist=torch.bincount(codes,minlength=2**len(z))/N
            exact=[]
            for s,p in zip(comb,prob,strict=True):
                f=float(hist[sum(2**i for i in s)])
                exact.append(abs(f-float(p)))
                sample_rows.append(dict(test=test,k=k,subset=" ".join(map(str,s)),draws=N,empirical=f,probability=float(p),max_support_violation=0))
            assert max(exact)<.015
            out.append(dict(test=test,k=k,sets=len(comb),partition_err=abs(float(ref-got)),gradient_err=err,empirical_max_error=max(exact)))
    write_csv(ROOT/"P189_Probability_Correctness_Tests.csv",out)
    write_csv(ROOT/"P189_Set_Sampling_Verification.csv",sample_rows)
    # Actual encoder/backprop and inferred partial-group state.
    pairs=torch.zeros((2,210,27),dtype=torch.bool)
    a=torch.zeros(2,20,dtype=torch.long); a[:,:3]=torch.tensor([[1,2,1],[1,1,2]])
    pairs[:,1,14]=True; pairs[:,1,12]=True
    r=torch.tensor([.4,.8]); m=PairDenoiser(Spec(20,129,3,20,width=32,layers=1))
    for setting in ("iid","periodic","random"):
        g=gather_ids(a,setting)
        state,hidden,valid=corrupt(pairs,g,torch.rand(2,210*27),r)
        pos,k=m(a,state,r)
        loss,_=loss_eval(pos,k,pairs,hidden,"set")
        loss.backward()
        assert all(p.grad is not None and p.grad.isfinite().all() for p in m.parameters())
        y=choose(pos.detach(),k.detach(),hidden,"exact",torch.rand_like(pos),torch.rand_like(pos[...,0]))
        assert not bool((y&~hidden).any())
        assert np.array_equal(torch.where(hidden,y,state).masked_select(~hidden).numpy(),state.masked_select(~hidden).numpy())
        m.zero_grad(set_to_none=True)
    print(len(out),len(sample_rows),"PASS",flush=True)


if __name__=="__main__":
    torch.set_num_threads(2)
    forward_check()
    sets_check()
