"""CPU mode-recovery smoke. Real MP-20 distribution is deliberately outside this gate."""
import numpy as np
import torch
from torch import nn
from common121 import H,AUD,load,save,timer,wrap

def net(d,s):
    return nn.Sequential(nn.Linear(d,48),nn.SiLU(),nn.Linear(48,48),nn.SiLU(),nn.Linear(48,s))

def target(q,mode):
    v=torch.where(mode>0,torch.tensor(.19),torch.tensor(-.19))
    # One chart on a two-site torus crossed with Cholesky SPD parameters.
    return torch.stack([.25+.09*q+v,.45-.03*q+v*.6,.35+q*.05-v*.3,
                       .5+q*.08+v,.8+q*.07-v,.6+v*.45,.04*q,-.05+v*.1,.08*q],dim=-1)

def params(q):
    return torch.stack((q,q.square(),torch.sin(q)),dim=-1)

def product_loss(y,x):
    diff=y-x
    delta=torch.cat(((diff[...,:3]+.5)%1-.5,diff[...,3:]),dim=-1)
    return delta.square().mean(-1)

def sample(m,name,x,k):
    n=len(x); a=x[:,None,:].expand(n,k,3).reshape(-1,3)
    if name=="Point":y=m(a)
    elif name=="MDN":
        v=m(a)
        z=torch.softmax(v[:,:2],-1).multinomial(1).squeeze(1)
        mu=v[:,2:20].reshape(-1,2,9)[torch.arange(len(z)),z]
        sigma=v[:,20:].reshape(-1,2,9).clamp(-5,0)[torch.arange(len(z)),z].exp()
        y=mu+sigma*torch.randn_like(mu)
    elif name=="CVAE":
        y=m[1](torch.cat((a,torch.randn(len(a),3)),dim=1))
    else:
        y=torch.randn(len(a),9)*.3+.45
        for j in range(20):
            t=torch.full((len(a),1),j/20)
            y=y+m(torch.cat((a,y,t),1))/20
    return y.reshape(n,k,9)

@timer
def A():
    census=load(AUD/"data/census.json")
    torch.set_num_threads(1)
    scores=[]
    for seed in (12101,12102,12103):
        torch.manual_seed(seed)
        q=torch.randn(1200).clamp(-2,2)
        y=target(q,torch.randint(0,2,(len(q),)))+torch.randn(len(q),9)*.012
        x=params(q)
        q1=torch.linspace(-1.7,1.7,100)
        xt=params(q1)
        yy=torch.stack((target(q1,torch.zeros_like(q1)),target(q1,torch.ones_like(q1))),1)
        for name in ("Point","MDN","CVAE","CFM"):
            torch.manual_seed(seed)
            m=(nn.ModuleList((net(12,6),net(6,9))) if name=="CVAE" else
               net(13,9) if name=="CFM" else net(3,38 if name=="MDN" else 9))
            opt=torch.optim.Adam(m.parameters(),lr=.003)
            for step in range(600):
                idx=torch.randint(0,len(x),(64,))
                a,b=x[idx],y[idx]
                if name=="Point":
                    loss=product_loss(m(a),b).mean()
                elif name=="MDN":
                    v=m(a)
                    mu=v[:,2:20].reshape(-1,2,9)
                    d=(b[:,None,:]-mu)
                    d=torch.cat(((d[...,:3]+.5)%1-.5,d[...,3:]),-1)
                    ls=v[:,20:].reshape(-1,2,9).clamp(-5,0)
                    lp=(-.5*(d/ls.exp()).square()-ls).sum(-1)
                    loss=-torch.logsumexp(lp+v[:,:2].log_softmax(-1),dim=1).mean()
                elif name=="CVAE":
                    mu,lv=m[0](torch.cat((a,b),1)).chunk(2,dim=1)
                    z=mu+(lv*.5).exp()*torch.randn_like(mu)
                    loss=product_loss(m[1](torch.cat((a,z),1)),b).mean()+.012*.5*(mu.square()+lv.exp()-lv-1).mean()
                else:
                    # One supported chart; select shortest lifted torus path and fit joint velocity.
                    z=torch.randn_like(b)*.3+.45
                    d=b-z
                    d=torch.cat(((d[:,:3]+.5)%1-.5,d[:,3:]),1)
                    t=torch.rand(len(a),1)
                    pt=z+t*d
                    pp=torch.cat((pt[:,:3]%1,pt[:,3:]),1)
                    loss=(m(torch.cat((a,pp,t),1))-d).square().mean()
                opt.zero_grad();loss.backward();opt.step()
            with torch.no_grad():
                # Chart projection is applied to the CFM evaluation integrator at each step.
                if name=="CFM":
                    yinit=torch.randn(100*16,9)*.3+.45
                    a=xt[:,None,:].expand(100,16,3).reshape(-1,3)
                    z=yinit
                    for j in range(20):
                        inp=torch.cat((z[:,:3]%1,z[:,3:]),1)
                        z=z+m(torch.cat((a,inp,torch.full((len(a),1),j/20)),1))/20
                    z=z.reshape(100,16,9)
                else:z=sample(m,name,xt,16)
                dist=product_loss(z[:,:,None,:],yy[:,None,:,:]).sqrt()
                oracle=(dist.min(1).values<.06).float().mean()
                blind=(dist[:,0,:]<.06).float().mean()
                both=(dist.min(1).values.max(1).values<.06).float().mean()
                # First three diagonal entries use exp in the triangular factor, always SPD.
                a=z[:,:,3:6].exp()
                scores.append(dict(seed=seed,method=name,parameters=sum(p.numel() for p in m.parameters()),
                  top1_blind_coverage=float(blind),oracle16=float(oracle),both_modes_16=float(both),
                  min_cholesky_diagonal=float(a.min()),steps=600))
    from common121 import emit
    emit(H/"data/A_synthetic_scores.csv",scores)
    return dict(natural_groups=census["shape_sites_same_header_groups"],natural_test=census["shape_sites_same_header_test_groups"],
                status="STOP" if census["shape_sites_same_header_groups"]<30 or census["shape_sites_same_header_test_groups"]<10 else "CONDITIONAL GO",
                rows=scores,real_split_run=False,scope="synthetic one reference + offset relative site; no real top-k or MLIP ranking")
