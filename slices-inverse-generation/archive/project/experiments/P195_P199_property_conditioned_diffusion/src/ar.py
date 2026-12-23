"""Native v4.0.2 dual-prop MatterGPT trained with an explicit unknown-CS input."""
from pathlib import Path
from time import perf_counter
import math
import torch
import numpy as np
from torch.nn import functional as F
from model import MatterGPT, MatterGPTConfig
from model141 import BOS, EOS, rng_vocab, V4
from data189 import dump, read_rows, seed, sha
from conditional import D, fail_guard
from gain179 import C2, TOKENS, as_words, c2
from mask30 import Masks, Prefix

CONFIG=dict(vocab_size=len(rng_vocab),block_size=415,n_layer=1,n_head=4,n_embd=96,
            num_props=2,use_flash_attn=False,embd_pdrop=0.0,resid_pdrop=0.0,attn_pdrop=0.0)
ATOM_IDS={rng_vocab[w] for w in C2.elements}


def build():
    from model import __file__ as source
    assert Path(source).resolve()==(V4/"model.py").resolve()
    return MatterGPT(MatterGPTConfig(**CONFIG))


def token_data():
    seq=[tuple(rng_vocab[w] for w in as_words((),v["atoms"],v["raw_edges"]))+(EOS,) for v in read_rows()]
    lengths=np.array([len(s) for s in seq])
    assert lengths.max()<=CONFIG["block_size"]
    data=np.full((len(seq),int(lengths.max())),EOS,dtype=np.int64)
    for j,row in enumerate(seq):
        data[j,:len(row)]=row
    return data,lengths


def train(steps):
    import json
    dev=torch.device("cuda")
    fail_guard(dev)
    begin=perf_counter()
    out=D/"training"/"AR"
    out.mkdir(exist_ok=False)
    label=np.load(D/"labels.npz")
    pp=torch.tensor((label["y"]-label["loc"])/label["scale"],device=dev,dtype=torch.float32)
    tokens,length=token_data()
    xx=torch.tensor(tokens,device=dev)
    torch.manual_seed(19501)
    net=build().to(dev)
    batchsize=32
    rng=np.random.default_rng(19501)
    v=rng.choice(label["Validation"],256,replace=False)
    mask=torch.arange(tokens.shape[1],device=dev)[None,:]
    np_train=label["Train"]
    # Keep the marginal sampling uniform while reducing padding. Each anchor has
    # a same-length bucket, chosen with probability proportional to its size.
    buckets=[np_train[(length[np_train]>=a)&(length[np_train]<a+24)] for a in range(0,432,24)]
    prob=np.array([len(q) for q in buckets])/len(np_train)
    assert abs(prob.sum()-1)<1e-9
    dump(out/"config.json",dict(model=CONFIG,params=sum(x.numel() for x in net.parameters()),
                          source_model_sha=sha(V4/"model.py"),source_sha=sha(Path(__file__)),
                          steps=steps,batch=batchsize,unknown_cs="zero one-hot, trained on every row",
                          header="omit structure header for all training/fixed and free sampling",
                          exposure="fresh weights, uniform marginal over P196 Train"))
    seen=0
    def task(ii):
        n=int(length[ii].max())
        x=F.pad(xx[ii,:n-1], (1,0), value=BOS)
        y=xx[ii,:n].masked_fill(mask[:,:n]>=torch.tensor(length[ii,None],device=dev),-100)
        z=net(x,prop=pp[ii],sym=torch.zeros((len(ii),7),device=dev))[0]
        return F.cross_entropy(z.transpose(1,2),y),int(length[ii].sum())
    @torch.inference_mode()
    def evaluation():
        net.eval()
        loss=[float(task(i)[0]) for i in np.array_split(v,16)]
        net.train()
        return float(np.mean(loss))
    opt=torch.optim.AdamW(net.parameters(),lr=3.5e-4,fused=True)
    with (out/"learning.jsonl").open("x",buffering=1) as stream:
        for i in range(1,steps+1):
            bucket=buckets[int(rng.choice(len(buckets),p=prob))]
            panel=rng.choice(bucket,batchsize,replace=len(bucket)<batchsize)
            loss,count=task(panel)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            norm=torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step()
            seen+=count
            if i in (1,1000,3000,6000,12000,steps):
                lv=evaluation()
                assert math.isfinite(lv) and math.isfinite(float(norm))
                row=dict(step=i,val_loss=lv,tokens=seen,examples=i*batchsize,wall_s=perf_counter()-begin)
                if i>1:
                    f=out/f"step{i}.pt"
                    torch.save(net.state_dict(),f)
                    row["checkpoint_sha"]=sha(f)
                stream.write(json.dumps(row)+"\n")
                print(row,flush=True)
    dump(out/"receipt.json",dict(wall_s=perf_counter()-begin,updates=i,examples=i*batchsize,tokens=seen))


def load(p,dev):
    model=build()
    model.load_state_dict(torch.load(p,map_location="cpu",weights_only=True),strict=True)
    return model.to(dev).eval()


@torch.inference_mode()
def generate(model,prop,known_atoms,constrained,key,maxlen=415):
    dev=prop.device
    begin=perf_counter()
    num=len(prop)
    rng=torch.Generator(device=dev).manual_seed(seed("P197 AR pairing",key))
    known=list(known_atoms) if known_atoms is not None else []
    prefix=[rng_vocab[w] for w in known]
    x=torch.tensor([[BOS,*prefix]]*num,device=dev)
    traces=[prefix.copy() for j in range(num)]
    states=[Prefix(C2) for j in range(num)]
    m=Masks(C2)
    a_ids=torch.tensor(sorted(ATOM_IDS),device=dev)
    for s in states:
        for w in known:
            s.append(w)
    ended=[False]*num
    stops=["LENGTH"]*num
    sym=torch.zeros((num,7),device=dev)
    physical=0
    for j in range(len(prefix),maxlen):
        z=model(x,prop=prop,sym=sym)[0][:,-1,:].clone()
        physical+=1
        if known:
            z[:,a_ids]=-torch.inf
        if constrained:
            mask=torch.ones_like(z,dtype=torch.bool)
            all_rows,all_words=[],[]
            for i,s in enumerate(states):
                allowed=m.allowed_ids(s,maxlen-j) if not ended[i] else (EOS,)
                if known:
                    allowed=tuple(w for w in allowed if w not in ATOM_IDS)
                if not allowed:
                    ended[i],stops[i]=True,"DEAD_PREFIX"
                    allowed=(EOS,)
                all_rows.extend([i]*len(allowed))
                all_words.extend(allowed)
            mask[all_rows,all_words]=False
            z.masked_fill_(mask,-torch.inf)
        probs=z.softmax(-1)
        t=torch.rand((num,1),device=dev,generator=rng)
        tok=((probs.cumsum(-1)<t).sum(-1)).clamp_max(probs.shape[1]-1)
        for i,w in enumerate(tok.tolist()):
            if not ended[i]:
                if w==EOS:
                    ended[i],stops[i]=True,"EOS"
                else:
                    traces[i].append(w)
                    if constrained:
                        assert w in m.allowed_ids(states[i],maxlen-j)
                        states[i].append(TOKENS[w])
        if all(ended):
            break
        x=torch.cat((x,tok[:,None]),dim=1)
    out=[]
    wall=perf_counter()-begin
    for trace,stop in zip(traces,stops,strict=True):
        words=[TOKENS[k] for k in trace]
        atoms=[]
        for word in words:
            if word not in C2.elements:
                break
            atoms.append(word)
        text=" ".join(words)
        native=bool(text and stop=="EOS" and C2.native(text))
        c2_pass=bool(stop=="EOS" and c2(words)) if words else False
        assert (not constrained or stop!="EOS" or c2_pass)
        out.append(dict(text=text,tokens=trace,stop=stop,atom_labels=atoms,native=native,
                        c2=c2_pass,forward_calls=physical,wall=wall))
    return out


if __name__=="__main__":
    import sys
    train(int(sys.argv[1]))
