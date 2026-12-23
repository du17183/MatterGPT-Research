"""Use the same Transformer width/depth for near-length-matched statistical BPE."""
import numpy as np
import torch
from torch import nn
from train_codec153 import ARCH,CodecGPT
from codecs153 import PAD,VOC,WINDOW


class WideCodecGPT(CodecGPT):
    def __init__(self,n_rows):
        super().__init__()
        assert n_rows>VOC
        self.token=nn.Embedding(n_rows,ARCH["width"],padding_idx=n_rows-1)
        nn.init.normal_(self.token.weight,std=.02)
        with torch.no_grad():self.token.weight[n_rows-1].zero_()


def make_model(info):
    return WideCodecGPT(info["embedding_rows"]) if info.get("embedding_rows",VOC)>VOC else CodecGPT()


def initialize_wide(model,path,seed):
    z=torch.load(path,map_location="cpu",weights_only=True)
    b=z.pop("token.weight")
    for k,v in model.state_dict().items():
        if k!="token.weight":assert k in z and v.shape==z[k].shape
    w=model.token.weight.detach().cpu()
    g=torch.Generator().manual_seed(seed)
    w.normal_(std=.02,generator=g)
    w[:VOC-2].copy_(b[:VOC-2])
    w[-2:].copy_(b[-2:])
    z["token.weight"]=w
    model.load_state_dict(z,strict=True)


def make_arrays(rows,pad,system_names):
    seq=np.full((len(rows),WINDOW,3),pad,dtype=np.int16)
    prop=np.empty((len(rows),2),dtype=np.float32)
    sy=np.empty(len(rows),dtype=np.int64)
    lens=np.empty(len(rows),dtype=np.int32)
    orig=np.empty(len(rows),dtype=np.int32)
    for i,r in enumerate(rows):
        q=r["bpe"]
        seq[i,:len(q),0]=q
        prop[i]=r["prop"]
        sy[i]=system_names.index(r["system"])
        lens[i]=len(q)
        orig[i]=len(r["tokens"])
    return seq,prop,sy,lens,orig


def batch_wide(data,j,pad,device):
    t,p,s,n,raw_n=data
    length=int(n[j].max())
    y=torch.as_tensor(t[j,:length].copy(),dtype=torch.long,device=device)
    x=torch.full_like(y,pad)
    x[:,0,0]=pad-1
    x[:,1:]=y[:,:-1]
    return x,y,torch.as_tensor(p[j],device=device),torch.as_tensor(s[j],device=device),int(n[j].sum()),int(raw_n[j].sum())
