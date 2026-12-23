"""Real cached native/BPE/event decoding with transactional frozen C2 expansion."""
from collections import Counter,defaultdict
from copy import copy
from time import monotonic
from types import ModuleType
import hashlib
import math
import sys

import numpy as np
import torch
from p141core import SYSTEMS
from core153 import *
from codecs153 import C2,INDEX,WINDOW,NATIVE,TOKENS,EOS,PAD,VOC,CHAR,valid_append
from train_codec153 import ARCH,ARMS,CodecGPT,checked_guard
from constraints import Grammar
from mask30 import Masks,Prefix
from request_state_manager import stream


def sample(z,ids,u):
    ids=np.asarray(sorted(ids),dtype=np.int64)
    if ids.size==0:raise ValueError("empty C2 support")
    order=np.lexsort((ids,-z[ids]))[:50]
    ids=ids[order]
    s=z[ids].astype(np.float64)/.9
    p=np.exp(s-s.max())
    p/=p.sum()
    count=min(len(p),1+int(np.searchsorted(np.cumsum(p),.9,side="left")))
    est=np.cumsum(p[:count]);est/=est[-1]
    j=min(len(est)-1,int(np.searchsorted(est,u,side="right")))
    return int(ids[j])


def tree(spans):
    depth={}
    for i,s in enumerate(spans):
        if s==[EOS] and i!=len(spans)-1:continue
        root=depth
        for j in s:
            root=root.setdefault(j,{})
        assert None not in root
        root[None]=i
    return depth


class BPEActions:
    def __init__(self,spans,masks):
        self.trie=tree(spans);self.masks=masks;self.memo={}
    def support(self,state,remaining,forced=None):
        key=(self.masks.keys(state),remaining,forced)
        if key in self.memo:return self.memo[key]
        out=[]
        def visit(t,s,left,first):
            if None in t:out.append(t[None])
            nxt=set(self.masks.allowed_ids(s,left))
            if first and forced is not None:nxt &= {forced}
            for tok in nxt&t.keys():
                if tok==EOS and not (None in t[tok]):continue
                z=copy(s); z.append(TOKENS[tok]); visit(t[tok],z,left-1,False)
        visit(self.trie,copy(state),remaining,True)
        # This cache is a compile/runtime overhead, bounded and included in time.
        if len(self.memo)>50000:self.memo.clear()
        self.memo[key]=tuple(out)
        return self.memo[key]


def readouts(panel,draws,stage,arm):
    from infer146 import request
    for j,t in enumerate(panel):
        for d in range(draws):
            yield request(t,stage,arm,"center",d,j*draws+d)


@torch.inference_mode()
def samples(model,arm,weights,panel,gate,spans,bpe):
    out=[];sc=[]
    rng_vocab_=vocab()
    forced=rng_vocab_["0"]
    allowable=Masks(C2)
    bpeactions=BPEActions(spans,allowable) if arm=="bpe" else None
    width=len(spans) if arm=="bpe" else NATIVE
    base_rows=list(readouts(panel,8,"codec_pilot",arm))
    for g,t in enumerate(panel):
        gate.check()
        t0=monotonic()
        batch=base_rows[g*8:(g+1)*8]
        prompt=t["prompt"]
        assert prompt[-1]==forced
        raw_prompt=prompt[:-1]
        start=valid_append(Prefix(C2),allowable,raw_prompt,WINDOW)
        assert start is not None and start.phase=="atoms"
        work=[copy(start) for r in batch]
        seqs=[list(raw_prompt) for r in batch]
        tapes=[stream(r) for r in batch]
        gen=[True]*len(batch)
        term=["EOS_MISSING"]*len(batch)
        new_units=[0]*len(batch)
        tokens=bpe.encode("".join(map(CHAR,raw_prompt))).ids if arm=="bpe" else raw_prompt
        if arm=="bpe":assert tuple(u for z in tokens for u in spans[z])==tuple(raw_prompt)
        prop=torch.as_tensor([t["target"],t["reference_gap"]],device="cuda",dtype=torch.float32).expand(len(batch),-1).contiguous()
        sym=torch.as_tensor([SYSTEMS.index(t["system"])]*len(batch),device="cuda",dtype=torch.long)
        cond=model.encode_condition(prop,sym)
        tok=[VOC-2]+list(tokens)
        ctx=None
        phase_steps=0
        branch_compute=0.
        startmask=monotonic()
        for k,w in enumerate(tok):
            x=torch.tensor([[w,PAD,PAD]]*len(batch),device="cuda",dtype=torch.long).unsqueeze(1)
            h,ctx=model(x,cond,ctx,k,True)
        pos=len(tok)
        while any(gen) and pos<=WINDOW:
            gate.check()
            logits=model.distribution(h[:,0],width).cpu().numpy()
            unit=np.full((len(batch),3),PAD,dtype=np.int64);unit[:,0]=VOC-2
            interim={}
            first_used={};na=0
            for i,s in enumerate(work):
                if not gen[i]:continue
                legal=allowable.allowed_ids(s,WINDOW-len(seqs[i]))
                of=forced if not new_units[i] else None
                if arm=="bpe":
                    tok_ids=bpeactions.support(s,WINDOW-len(seqs[i]),of)
                else:tok_ids=(of,) if of is not None and of in legal else legal
                if not tok_ids:
                    gen[i]=False;term[i]="DEAD_PREFIX";continue
                tok_id=sample(logits[i],tok_ids,float(tapes[i][len(seqs[i])]))
                expanded=spans[tok_id] if arm=="bpe" else [tok_id]
                qu=valid_append(s,allowable,expanded,WINDOW-len(seqs[i]))
                if qu is None:raise AssertionError((arm,tok_id,len(seqs[i]),s.phase))
                first_used[i]=expanded
                unit[i,0]=tok_id
                if arm=="event" and tok_id in INDEX and s.phase in ("edge","atoms"):interim[i]=qu
                else:work[i]=qu
            if interim:
                aa=list(interim)
                vv=h[aa,0];u=torch.as_tensor(unit[aa,0],device="cuda")
                hs=model.substate(vv,u,1)
                prob2=model.distribution(hs,width).cpu().numpy()
                b=[]
                for j,i in enumerate(aa):
                    s=interim[i]; k=len(seqs[i])+1
                    u2=sample(prob2[j],allowable.allowed_ids(s,WINDOW-k),float(tapes[i][k]))
                    s.append(TOKENS[u2]);b.append(u2)
                    unit[i,1]=u2;first_used[i].append(u2)
                prob3=model.distribution(model.substate(hs,torch.as_tensor(b,device="cuda"),2),width).cpu().numpy()
                for j,i in enumerate(aa):
                    s=interim[i];k=len(seqs[i])+2
                    u3=sample(prob3[j],allowable.allowed_ids(s,WINDOW-k),float(tapes[i][k]))
                    s.append(TOKENS[u3]);unit[i,2]=u3;first_used[i].append(u3)
                    work[i]=s
            for i,e in first_used.items():
                seqs[i].extend(e);new_units[i]+=1
                if work[i].phase=="ended":
                    assert seqs[i][-1]==EOS
                    gen[i]=False;term[i]="EOS_FINISHED"
                if len(seqs[i])==WINDOW:gen[i]=False
            phase_steps+=1
            if any(gen):
                h,ctx=model(torch.as_tensor(unit,device="cuda").unsqueeze(1),cond,ctx,pos,True)
                pos+=1
        torch.cuda.synchronize()
        ms=monotonic()-t0
        sc.append(dict(arm=arm,target=t["target_id"],total_s=ms,main_prefill=len(tok),main_after_prefill=phase_steps-1,
              prompt_native=len(raw_prompt),batch_size=batch and len(batch),suffix_units_sum=sum(new_units),
              raw_suffix_tokens=sum(len(s)-len(raw_prompt) for s in seqs),valid_eos=term.count("EOS_FINISHED")))
        for rr,q,tpos,machine,tk in zip(batch,seqs,term,work,new_units,strict=True):
            finished=tpos=="EOS_FINISHED"
            if finished:
                check=valid_append(Prefix(C2),allowable,q,WINDOW)
                assert check is not None and check.phase=="ended"
            rr.update(record_id=f"{arm}:"+rr["request_id"],policy=arm,checkpoint_sha256=weights,terminal=tpos,
                       readout_status="OK" if finished else tpos,token_ids=q,slices=" ".join(TOKENS[i] for i in q[:-1]) if finished else "",
                       logical_tokens=len(q),compressed_suffix_steps=tk,completion_s=ms)
            out.append(rr)
        if (g+1)%8==0:print(arm,g+1,"groups",sum(z["total_s"] for z in sc),flush=True)
    return out,sc


def model_for(arm):
    ck=read(DATA/"codec_training"/arm/"receipt.json")["best"]
    assert sha(ck["checkpoint"])==ck["checkpoint_sha256"]
    m=CodecGPT()
    z=torch.load(ck["checkpoint"],map_location="cpu",weights_only=True)
    assert z["arm"]==arm and z["arch"]==ARCH
    m.load_state_dict(z["model"],strict=True)
    return m.cuda().eval(),ck["checkpoint_sha256"]


def main(lease):
    from tokenizers import Tokenizer
    from infer146 import decode
    import infer146
    infer146.DATA=DATA
    from condition141 import setup
    g=checked_guard(lease)
    s=SEC[7]
    target=read(P146/"manifests/discovery64.json")
    groups=defaultdict(list)
    for r in target:groups[r["difficulty"]].append(r)
    for a in groups.values():a.sort(key=lambda r:identity("N07|"+r["target_id"]))
    panel=[]
    while len(panel)<32:
        for tag,rr in sorted(groups.items()):
            if rr and len(panel)<32:panel.append(rr.pop(0))
    save(MAN/"codec_panel.json",panel)
    spans=read(s/"bpe_expansions.json")
    bpe=Tokenizer.from_file(str(s/"bpe_tokenizer.json"))
    dest=DATA/"codec_pilot";dest.mkdir()
    for arm in ARMS:
        m,h=model_for(arm)
        # Single-step cached target parity at a fixed legal sequence of singletons.
        with torch.inference_mode():
            p=torch.tensor([[-1.,.6]],device="cuda");c=m.encode_condition(p,torch.tensor([0],device="cuda"))
            ids=torch.tensor([[[VOC-2,PAD,PAD],[1,PAD,PAD],[2,PAD,PAD]]],device="cuda")
            a,_=m(ids,c)
            k=None;got=[]
            for j in range(3):
                q,k=m(ids[:,j:j+1],c,k,j,True);got.append(q)
            assert torch.max(abs(torch.cat(got,1)-a)).item()<2e-5
        raw,timing=samples(m,arm,h,panel,g,spans,bpe)
        table(s/f"{arm}_generation_profile.csv",timing)
        save(dest/f"{arm}_outputs.json",raw)
        save(dest/f"{arm}_receipt.json",dict(arm=arm,weight=h,requests=len(raw),wall_s=sum(r["total_s"] for r in timing),results=Counter(x["terminal"] for x in raw)))
        del m
    g.check()
    m,gr,cfg,h=setup("cuda","CURRENT_C2",INIT)
    decode(g,m,gr,cfg,INIT|{"sha256":h,"seed":9301},panel,("center",),("C2",),8,"CURRENT","codec_pilot")
    save(MAN/"codec_inference_done.json",dict(n=len(panel),predictions=4*len(panel)*8,arms=["native","bpe","event","CURRENT"]))
if __name__=="__main__":main(sys.argv[1])
