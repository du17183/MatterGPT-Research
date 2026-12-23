"""Paired frozen-field diagnostic and structural alignment on non-final validation rows."""
from collections import Counter
from time import perf_counter
import os
import numpy as np
import torch
from torch.nn import functional as F
from tokenizers import Tokenizer
from core159 import ROOT,DATA,MAN,P153,read,table,save,sha
from training159 import get_data
from train_codec153 import CodecGPT,arrays,batchitems
from codecs153 import NATIVE,PAD,CHAR,EOS

H=ROOT/"P159H_algorithm_ablation"


@torch.inference_mode()
def head_ablation(va):
    row=read(MAN/"frozen_baselines.json")["B3"]
    assert sha(row["path"])==row["sha256"]
    m=CodecGPT().eval()
    m.load_state_dict(torch.load(row["path"],map_location="cpu",weights_only=True)["model"],strict=True)
    dd=arrays(va,"event")
    outputs=[]
    for k in range(0,len(va),24):
        ix=np.arange(k,min(k+24,len(va)))
        x,y,c,s,_,_=batchitems(dd,ix,"event",NATIVE,"cpu")
        h,_=m(x,m.encode_condition(c,s))
        a,b,cc=y.unbind(-1)
        flags=b!=PAD
        a,b,cc=a[flags],b[flags],cc[flags]
        p=h[flags]
        h1a=m.substate(p,a,1)
        h2a=m.substate(h1a,b,2)
        h1b=p
        h2b=p
        # Mechanism removal without retraining tests this checkpoint's reliance only.
        for key,hw,target in (("v",h1a,b),("image",h2a,cc)):
            alt=h1b if key=="v" else h2b
            za=m.distribution(hw,NATIVE)
            zb=m.distribution(alt,NATIVE)
            aa=F.cross_entropy(za,target,reduction="none").numpy()
            bb=F.cross_entropy(zb,target,reduction="none").numpy()
            ce=(za.argmax(-1)==target).numpy()
            cf=(zb.argmax(-1)==target).numpy()
            n=0
            for rid,num in zip(ix,flags.sum(1).tolist(),strict=True):
                lim=n+num
                if num:
                    outputs.append(dict(id=va[rid]["id"],comp=va[rid]["comp"],field=key,fields=num,
                                        gold_path_nll=float(aa[n:lim].mean()),removed_values_nll=float(bb[n:lim].mean()),
                                        gold_path_acc=float(ce[n:lim].mean()),removed_values_acc=float(cf[n:lim].mean()),
                                        status="frozen teacher-forced diagnostic, no retraining and not free generation"))
                n=lim
    table(H/"P159H_Frozen_Field_Probe.csv",outputs)


def edge_alignment(va):
    root=DATA/"statistical_codecs"
    result=[]
    for meta in read(MAN/"statistical_tokenizer_match.json")["grid"]:
        cap=meta["requested_capacity"]
        tk=Tokenizer.from_file(str(root/f"bpe_{cap}.json"))
        spans=read(root/f"bpe_{cap}_spans.json")
        count=Counter()
        for r in va:
            wanted=set()
            at=0
            for w in r["units"]:
                if len(w)==3:wanted.add((at,at+3))
                at+=len(w)
            rx=tk.encode("".join(map(CHAR,r["tokens"][:-1]))).ids
            covered=set()
            pos=0
            for b in rx:
                n=len(spans[b])
                covered.add((pos,pos+n))
                pos+=n
            assert pos==at-1
            count["exact_edge_units"]+=len(wanted&covered)
            count["all_edges"]+=len(wanted)
            count["split_or_cross"]+=len(wanted-covered)
        result.append(dict(vocab=cap,arm="BPE",validation_structures=len(va),**count))
    _,v=0,sum(r["edges"] for r in va)
    result.append(dict(vocab=NATIVE,arm="event",validation_structures=len(va),exact_edge_units=v,all_edges=v,split_or_cross=0))
    table(H/"P159H_Edge_Alignment_Comparison.csv",result)


if __name__=="__main__":
    assert os.environ["CUDA_VISIBLE_DEVICES"]==""
    torch.set_num_threads(3)
    _,v=get_data()
    edge_alignment(v)
    head_ablation(v)
