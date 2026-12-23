"""Reversible sequence units. Every expansion can replay the frozen C2 transitions."""
from collections import Counter
from copy import copy
import math
from pathlib import Path

import numpy as np
from core153 import *
from model141 import BOS,EOS,rng_vocab
from constraints import Grammar
from mask30 import Masks,Prefix

TOKENS=tuple(k for k,v in sorted(rng_vocab.items(),key=lambda kv:kv[1]))
NATIVE=len(TOKENS)
PAD=511
VOC=512
C2=Grammar(rng_vocab)
ID_TOKEN=tuple(TOKENS)
INDEX={rng_vocab[str(i)] for i in range(20)}
CHAR_BASE=0x500
CHAR=lambda t:chr(CHAR_BASE+t)

def raw(text):
    return tuple(rng_vocab[w] for w in text.split())+(EOS,)

def valid_append(state,masks,ts,remaining):
    """Transactional expansion. The caller owns state and commits only the return."""
    updates=copy(state)
    for n,t in enumerate(ts):
        if t not in masks.allowed_ids(updates,remaining-n):
            return None
        updates.append(TOKENS[t])
    return updates

def event_encode(ts, verify=True):
    m=Masks(C2)
    state=Prefix(C2)
    answers=[]
    i=edges=0
    while i<len(ts):
        if ts[i] in INDEX and state.phase in ("atoms","edge"):
            event=ts[i:i+3]
            if len(event)!=3:
                raise ValueError("incomplete periodic edge")
            edges+=1
        else:event=ts[i:i+1]
        new=valid_append(state,m,event,WINDOW-i)
        if new is None:
            raise ValueError(f"frozen C2 rejected at {i} in {state.phase}")
        answers.append(tuple(event))
        i+=len(event)
        state=new
    if state.phase!="ended":
        raise ValueError("missing EOS")
    return answers,edges

def train_bpe(rows):
    from tokenizers import Tokenizer
    from tokenizers.models import BPE
    from tokenizers.trainers import BpeTrainer
    tok=Tokenizer(BPE())
    initial=[CHAR(t) for t in range(NATIVE)]
    tok.train_from_iterator(("".join(map(CHAR,r["tokens"][:-1])) for r in rows),
          BpeTrainer(vocab_size=383,min_frequency=2,initial_alphabet=initial,show_progress=False),length=len(rows))
    accepted=sorted(tok.get_vocab().items(),key=lambda a:a[1])
    spans=[tuple(ord(c)-CHAR_BASE for c in v) for v,_ in accepted]+[(EOS,)]
    assert all(0<=v<NATIVE for x in spans for v in x)
    return tok,spans

def transform(ts,rng):
    flat=list(ts)
    j=next(i for i,x in enumerate(flat) if x in INDEX)
    # Last contiguous element block directly precedes the first edge endpoint.
    s=j
    while s and TOKENS[flat[s-1]] in C2.elements:s-=1
    n=j-s
    relabel=rng.permutation(n)
    triple=[tuple(flat[i:i+3]) for i in range(j,len(flat)-1,3)]
    out=flat[:s]+[-1]*n
    for idx in range(n):
        out[s+int(relabel[idx])]=flat[s+idx]
    for i in rng.permutation(len(triple)):
        u,v,im=triple[i]
        u=int(relabel[int(TOKENS[u])]);v=int(relabel[int(TOKENS[v])])
        t=TOKENS[im]
        if rng.random()<.5:
            u,v=v,u
            t=t.translate(str.maketrans("+-","-+"))
        out.extend((rng_vocab[str(u)],rng_vocab[str(v)],rng_vocab[t]))
    return tuple(out)+(EOS,)

def safe_record(r):
    t=raw(r["seq"])
    e,n=event_encode(t)
    assert tuple(x for t0 in e for x in t0)==t
    return {"id":r["id"],"material":r["material"],"comp":r["composition"],"system":r["system"],"prop":r["prop"],
            "split":r["split"],"cif_sha":r["cif_sha"],"seq_sha":r["seq_sha"],"tokens":t,"units":e,"edges":n}

def main():
    out=SEC[7]
    rows=authentic()
    ok=[]; rejected=[]
    for i,r in enumerate(rows,1):
        try:ok.append(safe_record(r))
        except (ValueError,KeyError) as ex:
            rejected.append(dict(id=r["id"],group=r["composition"],split=r["split"],reason=str(ex)))
        if i%4000==0:print(i,len(ok),len(rejected),flush=True)
    bpe,bps=train_bpe([r for r in ok if r["split"]=="Train"])
    bpe.save(str(out/"bpe_tokenizer.json"))
    save(out/"bpe_expansions.json",bps)
    ee=len(bps)-1
    for r in ok:
        enc=tuple(bpe.encode("".join(map(CHAR,r["tokens"][:-1]))).ids)+(ee,)
        assert tuple(i for k in enc for i in bps[k])==r["tokens"]
        r["bpe"]=enc
    rng=np.random.default_rng(153098)
    selected=sorted((r for r in ok if r["split"]!="Train"),key=lambda r:identity("N07 transform|"+r["id"]))[:256]
    test=[]
    for r in selected:
        for _ in range(4):
            z=transform(r["tokens"],rng)
            ep,ee=event_encode(z)
            assert tuple(j for k in ep for j in k)==z
            assert ee==r["edges"] and len(z)==len(r["tokens"])
            test.append(dict(id=r["id"],tokens=len(z),edges=ee,transformed=True))
    # Lossless decoder identity also preserves direction, gauge, graph multiplicity,
    # and every original EOS. Explicitly test failed append leaves caller unchanged.
    p=Prefix(C2);m=Masks(C2)
    snapshot=(p.phase,p.header,p.coverage_bits)
    assert valid_append(p,m,(EOS,),415) is None and snapshot==(p.phase,p.header,p.coverage_bits)
    table(out/"Data_Manifest.csv",[dict(id=r["id"],material=r["material"],group=r["comp"],split=r["split"],
          raw_len=len(r["tokens"]),event_len=len(r["units"]),bpe_len=len(r["bpe"]),edges=r["edges"],
          cif_sha=r["cif_sha"],raw_seq_sha=r["seq_sha"]) for r in ok])
    table(out/"rejected_support.csv",rejected,["id","group","split","reason"])
    table(out/"codec_transformation_tests.csv",test)
    from p141core import emit_gzip
    emit_gzip(DATA/"codec_rows.jsonl.gz",ok)
    a=np.asarray([[len(r["tokens"]),len(r["bpe"]),len(r["units"]),r["edges"]] for r in ok])
    peaks=dict(avg=a.mean(0).tolist(),p50=np.percentile(a,50,axis=0).tolist(),p95=np.percentile(a,95,axis=0).tolist(),
               p99=np.percentile(a,99,axis=0).tolist(),cols=["raw","bpe","event","edges"])
    stat=dict(total=len(rows),c2_replay=len(ok),rejected=len(rejected),transformation_checks=len(test),roundtrips_per_codec=len(ok),
              n_splits=Counter(r["split"] for r in ok),native_vocab=NATIVE,bpe_vocab=len(bps),format="exact original EOS/order preserved",
              one_backbone_step_per_event_definition=True,stats=peaks,main_raw_saved=1-a[:,2].sum()/a[:,0].sum(),
              main_vs_bpe_saved=1-a[:,2].sum()/a[:,1].sum(),node_declaration_and_header_count=int(a[:,0].sum()-3*a[:,3].sum()-len(a)),
              endpoint_raw_tokens=int(2*a[:,3].sum()),image_raw_tokens=int(a[:,3].sum()))
    assert stat["main_raw_saved"]>.25,stat
    save(out/"codec_gate.json",stat)
    print(stat,flush=True)
if __name__=="__main__":main()
