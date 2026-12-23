"""Ordinary dual-property graph diffusion and property-only atom generation."""
from pathlib import Path
import math
import time
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from data189 import D as PMD, PAIRS, GAINS, seed, sha, dump
from pmd189 import PairDenoiser, group_ids, corrupt, loss_eval
from sample189 import model_for
from model184 import Spec

R = Path(__file__).resolve().parents[1]
D = R / "data"


class ConditionedPair(PairDenoiser):
    def __init__(self, spec):
        super().__init__(spec)
        self.properties = nn.Sequential(nn.Linear(4, spec.width), nn.SiLU(),
                                       nn.Linear(spec.width, spec.width, bias=False))
        nn.init.zeros_(self.properties[-1].weight)

    def forward(self, atoms, noisy, r, y, keep):
        if noisy.shape[1:] != (210, 27) or y.shape != keep.shape or y.shape[-1] != 2:
            raise ValueError("invalid shape in pair denoiser")
        cond = self.properties(torch.cat([y * keep, keep], dim=1)).unsqueeze(1)
        node = self.body.element(atoms) + self.body.node_pos.weight
        sa, sb = node[:, self.left], node[:, self.right]
        alpha = torch.stack([r, r.square(), torch.sin(r*math.pi), torch.cos(r*math.pi)], 1)
        inputs = torch.cat([sa, sb, sa*sb, (noisy==1).to(node.dtype),
                            (noisy==2).to(node.dtype)], -1)
        slot = (self.pair_input(inputs) + self.phase((self.left==self.right).long())
                + self.body.time(alpha).unsqueeze(1) + cond)
        pad = torch.cat([atoms==0, atoms[:, self.right]==0], 1)
        states = torch.cat([node, slot], 1)
        for block in self.body.blocks:
            states = block(states, src_key_padding_mask=pad)
        h = self.body.norm(states[:, self.spec.nodes:])
        positive, k = self.head(h).split((27,28),-1)
        return positive + .1*(k[...,:27]+k[...,27:]), k


class Composition(nn.Module):
    """Sequential ordered atom sampler. 0 is EOS and a separate ID is BOS."""
    def __init__(self, elements, width=96):
        super().__init__()
        self.elements = elements
        self.bos = elements+1
        self.emb = nn.Embedding(elements+2, width)
        self.cond = nn.Sequential(nn.Linear(2,width), nn.SiLU(), nn.Linear(width,width))
        self.cell = nn.GRU(width * 2, width, batch_first=True)
        self.out = nn.Linear(width, elements+1)

    def forward(self, tokens, properties, state=None):
        condition = self.cond(properties)[:,None,:].expand(-1,tokens.shape[1],-1)
        z, state = self.cell(torch.cat((self.emb(tokens), condition), dim=-1), state)
        return self.out(z), state

    def objective(self,a,y):
        previous = F.pad(a, (1,0), value=self.bos)
        target = F.pad(a, (0,1), value=0)
        valid = torch.arange(target.shape[1], device=a.device)[None] <= a.ne(0).sum(1,keepdim=True)
        z,_ = self(previous,y)
        return F.cross_entropy(z[valid], target[valid])

    @torch.inference_mode()
    def generate(self,y,g):
        b = len(y)
        token = torch.full((b,1),self.bos,device=y.device,dtype=torch.long)
        state = None
        atoms = torch.zeros((b,20),device=y.device,dtype=torch.long)
        active = torch.ones(b,device=y.device,dtype=torch.bool)
        used = 0
        for i in range(20):
            z,state = self(token,y,state)
            z = z[:,0,:]
            if i == 0:
                z[:,0] = -torch.inf
            # Fixed uniform tape per row and step, even after EOS.
            u = torch.rand((b,1),device=y.device,generator=g)
            token = (z.softmax(-1).cumsum(-1)<u).sum(-1,keepdim=True).clamp_max(self.elements)
            sampled = token[:,0]
            active &= sampled.ne(0)
            atoms[:,i] = torch.where(active,sampled,0)
            used += 1
            if not active.any():
                break
        return atoms, used


def receipt_dump(path, **data):
    dump(path, data)


def load_inputs(dev):
    label = np.load(D / "labels.npz")
    arr = np.load(PMD / "channels.npz")
    aa = torch.as_tensor(arr["atoms"], device=dev, dtype=torch.long)
    graph = torch.as_tensor(np.unpackbits(arr["graph"], axis=-1, count=27), device=dev, dtype=torch.bool)
    y = torch.tensor((label["y"]-label["loc"])/label["scale"],device=dev,dtype=torch.float32)
    mask = aa[:,torch.tensor(PAIRS,device=dev)[:,1]].ne(0)[:,:,None].expand(-1,-1,27)
    return aa,graph,y,mask,label


def fail_guard(dev):
    if dev.type == "cuda":
        import os
        assert os.environ["P199_GPU_UUID"] == os.environ["CUDA_VISIBLE_DEVICES"]
        assert torch.cuda.device_count() == 1
        torch.set_float32_matmul_precision("high")
    torch.set_num_threads(2)


def build(mode,dev,seed_value=19501):
    torch.manual_seed(seed_value)
    base,digest = model_for("C1",24000,"cpu")
    spec=base.spec
    if mode=="composition":
        return Composition(spec.elements).to(dev),spec,digest
    model=ConditionedPair(spec)
    incompatible=model.load_state_dict(base.state_dict(),strict=False)
    assert not incompatible.unexpected_keys and {x.split(".")[0] for x in incompatible.missing_keys}=={"properties"}
    return model.to(dev),spec,digest


def train(args):
    import json
    from dataclasses import asdict
    device=torch.device(args.device)
    fail_guard(device)
    begin=time.monotonic()
    aa,graph,y,valid,label=load_inputs(device)
    rng=np.random.default_rng(args.seed)
    dev=device
    val=rng.choice(label["Validation"],256,replace=False)
    tr=label["Train"]
    model,spec,digest=build(args.arm,dev,args.seed)
    h=D / "training" / args.arm
    h.mkdir(parents=True,exist_ok=False)
    receipt_dump(h/"config.json",arm=args.arm,spec=asdict(spec),seed=args.seed,steps=args.steps,batch=args.batch,
                 train_source_sha=sha(D/"labels.npz"),parent_sha=digest,source_sha=sha(Path(__file__)),
                 drop_both=0.15 if args.arm=="D1" else 0.,drop_one_given_both=0.10 if args.arm=="D1" else 0.,
                 parameters=sum(p.numel() for p in model.parameters()),lr=0.00035)
    totals = dict(examples=0,updates=0,forwards=0,backwards=0)
    if args.arm=="D1":
        with torch.inference_mode():
            original,_ = model_for("C1",24000,dev)
            zz=torch.full(graph[:2].shape,2,device=dev)
            rt=torch.tensor([1.,.5],device=dev)
            kept=torch.ones((2,2),device=dev)
            x=model.eval()(aa[:2],zz,rt,y[:2],kept)[0]
            torch.testing.assert_close(x,original(aa[:2],zz,rt)[0],rtol=0,atol=0)
            model.train()
            del original
    ids=torch.arange(5670,device=dev).reshape(1,210,27)
    def batch(index,g,training,t_fixed=None):
        a,c,p,m=aa[index],graph[index],y[index],valid[index]
        if args.arm=="composition":
            loss=model.objective(a,p)
            return loss,{}
        t = torch.full((len(a),),t_fixed,device=dev) if t_fixed is not None else (
            torch.rand((len(a),),device=dev,generator=g)*.90+.1)
        tape=torch.rand((len(a),5670),device=dev,generator=g)
        masked,hidden,_=corrupt(c,torch.where(m,ids,-1),tape,t)
        keep=torch.ones_like(p) if args.arm=="D1" else torch.zeros_like(p)
        if training and args.arm=="D1":
            draw=torch.rand((len(a),1),device=dev,generator=g)
            axis=torch.randint(0,2,(len(a),1),device=dev,generator=g)
            keep.scatter_(1,axis,torch.where((draw>=.15)&(draw<.235),0.,1.))
            keep=keep*(draw>=.15)
        z,k=model(a,masked,t,p,keep)
        return loss_eval(z,k,c,hidden,"bce")
    @torch.inference_mode()
    def eval_slice(index,fixed=None):
        stats={}
        model.eval()
        g=torch.Generator(device=dev).manual_seed(579)
        for ii in np.array_split(index,max(1,len(index)//16)):
            loss,s=batch(ii,g,False,fixed)
            stats["loss"]=stats.get("loss",0)+loss.item()*len(ii)/len(index)
            for k,v in s.items():
                stats[k]=stats.get(k,0)+v.item()
        if "positive" in stats:
            stats["f1"]=2*stats["tp"]/max(1,stats["positive"]+stats["pred"])
        model.train()
        return stats
    through=h/"learning.jsonl"
    g=torch.Generator(device=dev).manual_seed(args.seed)
    runs=[("overfit32",tr[:32],tr[:32],args.overfit),("train",tr,val,args.steps)]
    initial={k:v.clone() for k,v in model.state_dict().items()}
    with through.open("x",buffering=1) as stream:
        for phase,index,ev,nsteps in runs:
            opt=torch.optim.AdamW(model.parameters(),lr=.00035,fused=(dev.type=="cuda"))
            if phase=="train":
                model.load_state_dict(initial)
            before=eval_slice(ev,.5 if phase=="overfit32" else None)
            for i in range(1,nsteps+1):
                ix=rng.choice(index,size=min(args.batch,len(index)),replace=False)
                loss,_=batch(ix,g,True)
                opt.zero_grad(set_to_none=True)
                loss.backward()
                norm=nn.utils.clip_grad_norm_(model.parameters(),1.0)
                opt.step()
                totals["updates"]+=1
                totals["examples"]+=len(ix)
                totals["forwards"]+=1
                totals["backwards"]+=1
                if i not in {1,1000,3000,6000,12000,nsteps}:
                    continue
                assert math.isfinite(float(loss)) and math.isfinite(float(norm))
                after=eval_slice(ev,.5 if phase=="overfit32" else None)
                row=dict(stage=phase,step=i,baseline=before,eval=after,wall_s=time.monotonic()-begin,
                         training_loss=float(loss),norm=float(norm),counts=totals.copy())
                if phase=="train" and i!=1:
                    ck=h/f"step{i}.pt"
                    torch.save(dict(values=model.state_dict(),spec=asdict(spec),mode=args.arm,seed=args.seed),ck)
                    row.update(path=str(ck),sha=sha(ck))
                stream.write(json.dumps(row,allow_nan=False)+"\n")
                print(args.arm,phase,i,after["loss"],row["wall_s"],flush=True)
            if phase=="overfit32" and not (after["loss"]<before["loss"]):
                raise RuntimeError("overfit gate failed")
    receipt_dump(h/"receipt.json",status="PASS",wall_s=time.monotonic()-begin,**totals)


@torch.inference_mode()
def generate(model,atoms,y,tape_key,guidance=1.,steps=16,windows=None,trace=False,d0=False):
    dev=atoms.device
    g=torch.Generator(device=dev).manual_seed(seed("p199 iid",tape_key))
    times=torch.randint(1,steps+1,(len(atoms),210,27),device=dev,generator=g)
    present=atoms[:,model.right].ne(0)[:,:,None]
    state=torch.where(present,2,0).long().expand(-1,-1,27).clone()
    samples=[]
    forwards=0
    for t in range(steps,0,-1):
        rt=torch.full((len(atoms),),t/steps,device=dev)
        region = min(2,int((steps-t)*3/steps))
        yt=y[region] if y.ndim==3 else y
        active=torch.ones_like(yt)*(not d0)
        if windows is not None:
            active=active*torch.as_tensor(windows[region],device=dev)
        tape=torch.rand(state.shape,device=dev,generator=g)
        pick=times.eq(t)&present
        if guidance!=1.:
            lp, _=model(atoms.repeat(2,1),state.repeat(2,1,1),rt.repeat(2),
                        yt.repeat(2,1),torch.cat([active,torch.zeros_like(active)]))
            cond,uncond=lp.chunk(2)
            logits=uncond+guidance*(cond-uncond)
            forwards+=1
        else:
            logits,_=model(atoms,state,rt,yt,active)
            forwards+=1
        prob=logits.sigmoid()
        if trace:
            unknown=state.eq(2)
            samples.append(dict(step=t,positive=(state.eq(1).sum((1,2))).cpu().tolist(),
                                mask=unknown.sum((1,2)).cpu().tolist(),
                                expected=(prob*unknown).sum((1,2)).cpu().tolist()))
        state=torch.where(pick,(tape<prob).long(),state)
    assert not state.eq(2).any()
    return state.cpu().numpy(),forwards,samples


def load_model(path, dev):
    data=torch.load(path,map_location="cpu",weights_only=True)
    spec=Spec(**data["spec"])
    net=Composition(spec.elements) if data["mode"]=="composition" else ConditionedPair(spec)
    net.load_state_dict(data["values"],strict=True)
    return net.to(dev).eval()


def smoke():
    model,spec,_=build("D1","cpu")
    a=torch.zeros((2,20),dtype=torch.long)
    a[:,:3]=torch.tensor([[1,2,3],[2,2,4]])
    y=torch.randn((2,2),generator=torch.Generator().manual_seed(9))
    q,_,_=generate(model,a,y,"cpu-smoke",2.,4)
    q2,_,_=generate(model,a,y,"cpu-smoke",2.,4)
    assert np.array_equal(q,q2)
    assert np.all(q[:,6:]==0)
    z,k=model(a,torch.zeros((2,210,27),dtype=torch.long),torch.ones(2),y,torch.ones_like(y))
    (z.square().mean()+k.square().mean()).backward()
    assert model.properties[-1].weight.grad.norm()>0
    c=Composition(spec.elements)
    v=c.objective(a,y)
    v.backward()
    x,n=c.generate(y,torch.Generator().manual_seed(37))
    assert x.shape==a.shape and x[:,0].min()>0 and n<=20
    print("PASS exact RNG paired tape, padding, CFG, property gradients, composition EOS")


if __name__=="__main__":
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument("arm",choices=("D0","D1","composition","smoke"))
    cli.add_argument("--device",default="cuda")
    cli.add_argument("--seed",default=19501,type=int)
    cli.add_argument("--steps",default=12000,type=int)
    cli.add_argument("--overfit",default=240,type=int)
    cli.add_argument("--batch",default=32,type=int)
    a=cli.parse_args()
    smoke() if a.arm=="smoke" else train(a)
