"""Small hurdle density models. Raw negative ALIGNN readout is modeled explicitly."""
from math import pi
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

NQ,WQ=np.polynomial.legendre.leggauss(28)
EPS=1e-6
TINY=1e-9


def cdf(x):
    return torch.special.ndtr(x)


def gaussian_log(z):
    return -.5*(z.square()+np.log(2*pi))


def bounds_rect(lo,hi,a,b,rho):
    """P(lo<X<hi, a<Y<b) for standardized correlated normals."""
    z=torch.as_tensor(NQ,device=lo.device,dtype=lo.dtype)
    w=torch.as_tensor(WQ/2,device=lo.device,dtype=lo.dtype)
    low=cdf(lo)
    mass=(cdf(hi)-low).clamp_min(0)
    p=(low[...,None]+mass[...,None]*(1+z)/2).clamp(1e-10,1-1e-10)
    x=torch.special.ndtri(p)
    corr=rho[...,None]
    den=(1-corr.square()).sqrt()
    inside=(cdf((b[...,None]-corr*x)/den)-cdf((a[...,None]-corr*x)/den)).clamp_min(0)
    return (mass*(inside*w).sum(-1)).clamp(0,1)


def unpack(z,variant):
    # Category order: negative raw ALIGNN output, exact zero, positive output.
    cats=z[:,2:5].softmax(-1)
    muE=z[:,5:6].expand(-1,3)
    logE=z[:,6:7].expand(-1,3)
    if variant=="V4":
        muE=muE+z[:,7:10]
        logE=logE+.5*z[:,10:13]
    muB=z[:,13:15]
    sdB=z[:,15:17].clamp(-3,1.25).exp()
    rho=z[:,17:19].tanh()*.90 if variant=="V4" else z[:,17:19]*0.
    return cats,muE,logE.clamp(-3,1.25).exp(),muB,sdB,rho


def density_nll(z,y,variant,scale):
    cats,muE,sdE,muB,sdB,rho=unpack(z,variant)
    col=torch.arange(len(y),device=z.device)
    r=((y[:,1]>0).long()*2+(y[:,1]==0).long())
    e=(y[:,0]-scale[0])/scale[1]
    e_z=(e-muE[col,r])/sdE[col,r]
    lpE=gaussian_log(e_z)-sdE[col,r].log()-np.log(scale[1])
    logprob=cats[col,r].clamp_min(1e-12).log()+lpE
    j=(r==2).long()
    corr=rho[col,j]
    mag=y[:,1].abs().clamp_min(TINY)
    gap=(mag.log()-scale[2])/scale[3]
    v=(gap-muB[col,j])/sdB[col,j]
    s=(1-corr.square()).sqrt()
    conditional=gaussian_log((v-corr*e_z)/s)-s.log()-sdB[col,j].log()-np.log(scale[3])-mag.log()
    return -(logprob+torch.where(r!=1,conditional,0.))


def window(z,y,variant,scale,covariance=True):
    z=z.double()
    y=y.double()
    cats,muE,sdE,muB,sdB,rho=unpack(z,variant)
    if not covariance: rho=rho*0.
    loE=((y[:,0:1]-.35-scale[0])/scale[1]-muE)/sdE
    hiE=((y[:,0:1]+.35-scale[0])/scale[1]-muE)/sdE
    loB=y[:,1]-.50
    hiB=y[:,1]+.50
    lo=torch.stack([-hiB,loB],1).clamp_min(0.)
    hi=torch.stack([-loB,hiB],1).clamp_min(0.)
    def standardized(mag):
        v=(mag.clamp_min(1e-100).log()-scale[2])/scale[3]
        return (v-muB)/sdB
    sl,sh=standardized(lo),standardized(hi)
    indexes=[0,2]
    cont=bounds_rect(loE[:,indexes],hiE[:,indexes],sl,sh,rho)
    pcont=torch.where(hi>lo,cont,0.)
    zero=(cdf(hiE[:,1])-cdf(loE[:,1]))*(loB.le(0)&hiB.ge(0))
    return (cats[:,indexes]*pcont).sum(-1)+cats[:,1]*zero


@torch.inference_mode()
def samples(z,variant,scale):
    z=z.double()
    cats,muE,sdE,muB,sdB,rho=unpack(z,variant)
    quant=torch.quasirandom.SobolEngine(3,scramble=True,seed=207777).draw_base2(8).to(z)
    ni=torch.special.ndtri(quant[:,1:].clamp(.00001,.99999))
    k=(quant[:,0].reshape(1,-1,1)>cats.cumsum(-1)[:,None]).sum(-1).clamp_max(2)
    j=(k==2).long()
    X=ni[:,0][None,:]
    Y=ni[:,1][None,:]
    E=(muE.gather(1,k)+sdE.gather(1,k)*X)*scale[1]+scale[0]
    cr=rho.gather(1,j)
    L=muB.gather(1,j)+sdB.gather(1,j)*(cr*X+(1-cr.square()).sqrt()*Y)
    B=(L*scale[3]+scale[2]).exp()*(k-1)
    return torch.stack([E,B],-1)


class Encoder(nn.Module):
    def __init__(self,style,n_elements):
        super().__init__()
        self.style=style
        if style=="MLP":
            self.body=nn.Sequential(nn.Linear(n_elements+3,32),nn.SiLU(),nn.Linear(32,40),nn.SiLU())
            width=40
        else:
            dim=20 if style=="Transformer" else 28
            self.embed=nn.Embedding(n_elements+1,dim,padding_idx=0)
            self.count=nn.Linear(1,dim)
            if style=="Transformer":
                self.ctx=nn.TransformerEncoderLayer(dim,4,dim_feedforward=48,dropout=0.0,activation="gelu",
                                                       batch_first=True,norm_first=True)
            else:
                self.ctx=nn.Sequential(nn.Linear(dim,40),nn.SiLU(),nn.Linear(40,dim),nn.SiLU())
            self.combine=nn.Sequential(nn.Linear(dim+3,40),nn.SiLU())
            width=40
        self.head=nn.Linear(width,19)

    def forward(self, counts, idx, mult, y):
        size=counts.sum(1,keepdim=True)
        if self.style=="MLP":
            z=self.body(torch.cat((counts/size,size.log()/3.,y),1))
        else:
            padding=idx.eq(0)
            v=self.embed(idx)+self.count(mult.unsqueeze(-1).log1p())
            v=self.ctx(v,src_key_padding_mask=padding) if self.style=="Transformer" else self.ctx(v)
            pooled=(v*(~padding).unsqueeze(-1)).sum(1)/(~padding).sum(1,keepdim=True)
            z=self.combine(torch.cat((pooled,size.log()/3.,y),1))
        return self.head(z)


def fit_loss(z,y,R,J,cw,variant,scale):
    valid=F.binary_cross_entropy_with_logits(z[:,0],R,reduction="none")
    direct=F.binary_cross_entropy_with_logits(z[:,1],J,reduction="none")
    av=lambda l,w:(l*w).sum()/w.sum()
    if variant=="V2":
        return av(direct,cw),av(valid,cw),None
    if variant=="V5":
        n=torch.isfinite(y).all(-1)&R.bool()
        if n.any():
            E=(y[n,0]-scale[0])/scale[1]
            L=y[n,1].sign()*y[n,1].abs().log1p()
            guess=z[n,5:7]
            errors=F.smooth_l1_loss(guess,torch.stack((E,L),1),reduction="none").sum(1)
            loss=av(errors,cw[n])
        else: loss=z[:,5].sum()*0.
        return av(direct+valid,cw)+.25*loss,av(valid,cw),loss
    n=torch.isfinite(y).all(-1)&R.bool()
    lp=av(density_nll(z[n],y[n],variant,scale),cw[n]) if n.any() else z[:,5].sum()*0.
    return av(valid,cw)+.5*lp,av(valid,cw),lp


@torch.inference_mode()
def inference(z,target,variant,scale,r_prior,extra=False):
    r=z[:,0].sigmoid() if variant!="V2" else torch.full_like(z[:,0],r_prior)
    if variant in ("V2","V5"):
        answer={"R":r,"J":z[:,1].sigmoid()}
        if variant=="V5":
            q=z[:,6]
            answer["median"]=torch.stack([z[:,5]*scale[1]+scale[0],q.sign()*q.abs().exp().sub(1.)],1)
        return answer
    p=window(z,target,variant,scale)
    ans={"R":r,"J":r*p,"property_window":p}
    if extra:
        xx=samples(z,variant,scale)
        quant=torch.quantile(xx,torch.tensor([.05,.5,.95],dtype=xx.dtype,device=xx.device),dim=1)
        ans.update({"low":quant[0],"median":quant[1],"high":quant[2]})
        if variant=="V4":
            ans.update({"J_indcov":r*window(z,target,variant,scale,covariance=False),"J_no_R":p})
    return ans
