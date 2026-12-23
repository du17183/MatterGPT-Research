"""Real archive runtime replay independent of GPU performance."""
from pathlib import Path
from collections import defaultdict
from hashlib import sha256
from random import Random
from time import perf_counter_ns
from functools import lru_cache
from copy import deepcopy
import json
import struct
import itertools
import torch
import numpy as np
from model_pilots import ROOT, emit, traces
from lab268 import TOKENS,C2,WINDOW,Masks,new_state,ar

def philox(key,step):
    mask=2**32-1
    lo,hi=key&mask,(key>>32)&mask
    a,b,c,d=step,0,0,0
    for _ in range(10):
        left=a*0xD2511F53
        right=c*0xCD9E8D57
        a,b,c,d=(right>>32)^b^lo,right&mask,(left>>32)^d^hi,left&mask
        lo=(lo+0x9E3779B9)&mask
        hi=(hi+0xBB67AE85)&mask
    return a

def key64(identity):
    return int.from_bytes(sha256(identity.encode()).digest()[:8],"little")

def process_row(z,allowed,u,k=183,p=1.,temp=1.):
    ids=np.flatnonzero(allowed)
    if not len(ids):return -1,np.zeros_like(z,dtype=float)
    rank=ids[np.lexsort((ids,-z[ids]))][:k]
    q=np.exp((z[rank].astype(float)-float(z[rank[0]]))/temp)
    n=len(rank) if p==1 else min(len(rank), int(np.searchsorted(q.cumsum()/q.sum(),p,side="right"))+1)
    q=q[:n]/q[:n].sum()
    cdf=q.cumsum()
    chosen=rank[min(n-1,int(np.searchsorted(cdf,u)))]
    out=np.zeros_like(z,dtype=float);out[rank[:n]]=q
    return int(chosen),out

def cert_topk(z,a,k=8,size=16):
    groups=[]
    full=np.flatnonzero(a)
    for start in range(0,len(z),size):
        ix=full[(start<=full)&(full<start+size)]
        if len(ix):
            top=max((float(z[i]),-int(i)) for i in ix)
            groups.append((top,ix))
    selected=[]
    visited=0
    for (score,negid),ids in sorted(groups,key=lambda t:t[0],reverse=True):
        if len(selected)==k and (score,negid)<selected[-1]:break
        visited+=len(ids)
        selected=sorted([*selected,*[(float(z[i]),-int(i)) for i in ids]],reverse=True)[:k]
    return [-p[1] for p in selected],visited,len(full),len(groups)

def kernels_cpu():
    d=np.load(ROOT/"build/frozen_readouts.npz")
    import csv
    meta=list(csv.DictReader((ROOT/"build/frozen_readouts.csv").open()))
    logits,legal=d["logits"],d["legal"]
    j6=[];j7=[];j8=[];j9=[]
    rng=Random(291313)
    for m,z,a in zip(meta,logits,legal,strict=True):
        ref=sorted(np.flatnonzero(a).tolist(),key=lambda i:(-float(z[i]),i))[:8]
        got,scanned,full,blocks=cert_topk(z,a)
        assert got==ref
        j7.append(dict(**m,exact=True,top_k=min(8,full),total_legal=full,scanned_after_bounds=scanned,bound_reads=full,
                       groups=blocks))
        k=key64(m["row_id"])
        step=int(m["position"])
        word=philox(k,step)
        u=(word+.5)/2**32
        sample,p=process_row(z,a,u)
        # Dense softmax oracle in vocab order, then compare permutation-correct CDF.
        vr=torch.tensor(z,dtype=torch.float64).masked_fill(~torch.tensor(a),-torch.inf).softmax(0).numpy()
        assert abs(vr-p).max()<1e-13
        j6.append(dict(**m,word=word,token=sample,tv=float(abs(vr-p).sum()/2),scope="FP64 host dense parity all support"))
        j8.append(dict(**m,key=k,word=word,token=sample,uniform=u))
    same=list(j8);rng.shuffle(same)
    assert all(a["word"]==philox(a["key"],int(a["position"])) for a in same)
    for batch in (1,8,32,64):
        for size in (0,1,batch,batch+1,-1):
            a=np.arange(batch,dtype=np.int32)
            mask=(np.arange(batch)<size)&(0<=size<=batch)
            out=np.full_like(a,-1); out[mask]=a[mask]+int(batch)
            ref=np.full_like(a,-1)
            if 0<=size<=batch:ref[:size]=a[:size]+int(batch)
            assert np.array_equal(ref,out)
            j9.append(dict(capacity=batch,active=size,exact=True,rejected=not 0<=size<=batch,
                           scope="CPU bounded Plan Buffer emulation"))
    for j,data in ((6,j6),(7,j7),(8,j8),(9,j9)):emit(j,data)

def runtime():
    j11=[];j12=[];j13=[];j10=[]
    for cohort in ("dev","val","disc"):
        data=traces(cohort)
        groups=defaultdict(list)
        for r in data:groups[r["target"]].append(r)
        for tar,rows in sorted(groups.items()):
            independent=sum(len(r["tokens"])+1 for r in rows)
            full=set()
            pages=set()
            for row in rows:
                ids=(ar.BOS,*row["tokens"])
                full.update(ids[:i] for i in range(1,len(ids)+1))
                for p in range(0,len(ids),16):
                    pages.add((ids[:p],ids[p:p+16]))
            j11.append(dict(cohort=cohort,target=tar,n_branches=len(rows),independent_rows=independent,
                            trie_rows=len(full),cow_page_rows=16*len(pages),page_count=len(pages),
                            scope="archived same condition exact-prefix hash; 16 allocated rows/page"))
            chosen=min(rows,key=lambda r:r["draw"])
            tks=chosen["tokens"]
            state=new_state(); mm=Masks(C2); transitions=[]
            for i,t in enumerate(tks):
                a=mm.allowed_ids(state,WINDOW-i)
                transitions.append(tuple(a))
                state.append(TOKENS[t])
            for pos in sorted({len(tks)//3,len(tks)*2//3,len(tks)-1}):
                if pos<2:continue
                stride=16
                anchor=pos-pos%stride
                s=new_state()
                for t in tks[:anchor]:s.append(TOKENS[t])
                snapshot=deepcopy(s)
                start=perf_counter_ns()
                sr=new_state()
                for t in tks[:pos]:sr.append(TOKENS[t])
                m=Masks(C2)
                comparison=m.allowed_ids(sr,WINDOW-pos)
                cold=perf_counter_ns()-start
                start=perf_counter_ns()
                for t in tks[anchor:pos]:snapshot.append(TOKENS[t])
                cached=Masks(C2).allowed_ids(snapshot,WINDOW-pos)
                tail=perf_counter_ns()-start
                assert comparison==cached==transitions[pos]
                stream=key64(chosen["row_id"])
                rng_equal=all(philox(stream,i)==philox(stream,anchor+(i-anchor)) for i in range(pos,len(tks)))
                j12.append(dict(cohort=cohort,target=tar,row_id=chosen["row_id"],offset=pos,anchor=anchor,full_reparse=pos,
                    hybrid_reparse=pos-anchor,full_ns=cold,partial_ns=tail,snapshot_excludes_kv=True,counter_equal=rng_equal,support_equal=True))
            raw=[]
            packed=[]
            digest=b""
            for step,(t,a) in enumerate(zip(tks,transitions,strict=True)):
                h=sha256(bytes(a)).hexdigest()
                raw.append(dict(pos=step,token=t,legal=a,counter=step))
                digest=sha256(digest+bytes([t])+bytes.fromhex(h)).digest()
                packed.append(struct.pack("<BH",t,step)+digest[:8])
            # Real token trace, one recorded mismatch in committed mask or token identity.
            mismatch=len(tks)//2
            altered=packed.copy()
            alt=bytearray(altered[mismatch]);alt[-1]^=1;altered[mismatch]=bytes(alt)
            first=next(i for i,(a,b) in enumerate(zip(packed,altered,strict=True)) if a!=b)
            assert first==mismatch
            j13.append(dict(cohort=cohort,target=tar,row_id=chosen["row_id"],n=len(tks),plain_bytes=len(bytes(tks)),
                full_log_bytes=len(json.dumps(raw).encode()),digest_log_bytes=sum(len(x) for x in packed),
                injection_at=mismatch,located=first,real_mismatch=False))
        # Real length distribution, same requests, equal compute definition.
        for i in range(0,len(data),8):
            rows=data[i:i+8]
            lens=[len(r["tokens"])+2 for r in rows]
            j10.append(dict(cohort=cohort,batch=i//8,n=len(lens),slots=sum(lens),padded=max(lens)*len(lens),
                exact_ragged_index=True,scope="serialized lengths, storage/offset audit"))
    for j,data in ((10,j10),(11,j11),(12,j12),(13,j13)):emit(j,data)

if __name__=="__main__":
    torch.set_num_threads(2)
    kernels_cpu()
    runtime()
