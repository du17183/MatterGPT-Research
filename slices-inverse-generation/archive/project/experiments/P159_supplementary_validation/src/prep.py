"""Train-only compression comparison and reusable certified structures."""
import numpy as np
from tokenizers import Tokenizer
from tokenizers.models import BPE
from tokenizers.trainers import BpeTrainer
from codecs153 import CHAR,CHAR_BASE,NATIVE,EOS
from core159 import *

def corpus():
    allr=list(gzip_rows(P153/"data/codec_rows.jsonl.gz"))
    t=[r for r in allr if r["split"]=="Train"]
    v=sorted([r for r in allr if r["split"]=="Validation"],key=lambda r:identity("N07_validation|"+r["id"]))[:512]
    assert len(t)==19508 and not {r["comp"] for r in t}&{r["comp"] for r in v}
    assert [r["id"] for r in v]==read(P153/"manifests/codec_training_data_identity.json")["val_id"]
    return t,v

def build():
    t,v=corpus()
    d=DATA/"tokenizers"
    d.mkdir(exist_ok=True)
    val=["".join(map(CHAR,x["tokens"][:-1])) for x in v]
    lengths=np.array([len(x["tokens"]) for x in v])
    event=np.array([len(r["units"]) for r in v])
    mean=float(np.mean(event/lengths));q95=np.quantile(event,.95)
    estimates=[]
    for n in (383,768,832,896,928,960,1024,1152):
        tok=Tokenizer(BPE())
        tok.train_from_iterator(("".join(map(CHAR,r["tokens"][:-1])) for r in t),
            BpeTrainer(vocab_size=n,min_frequency=2,initial_alphabet=[CHAR(j) for j in range(NATIVE)],show_progress=False),length=len(t))
        spans=[tuple(ord(c)-CHAR_BASE for c in w) for w,i in sorted(tok.get_vocab().items(),key=lambda p:p[1])]+[(EOS,)]
        enc=[x.ids+[len(spans)-1] for x in tok.encode_batch(val)]
        assert all(tuple(i for k in q for i in spans[k])==tuple(r["tokens"]) for r,q in zip(v,enc,strict=True))
        lens=np.array([len(x) for x in enc])
        delta=float(np.mean(lens/lengths)/mean-1);tail=float(np.quantile(lens,.95)/q95-1)
        tok.save(str(d/f"bpe{n}.json"));save(d/f"spans{n}.json",spans)
        estimates.append(dict(capacity=n,active_vocab=len(spans),mean_r=np.mean(lens/lengths),p50_r=np.quantile(lens/lengths,.5),
                p95_r=np.quantile(lens/lengths,.95),p99_r=np.quantile(lens/lengths,.99),mean_length=np.mean(lens),
                p50_length=np.quantile(lens,.5),p95_length=np.quantile(lens,.95),p99_length=np.quantile(lens,.99),
                rel_mean_r=delta,rel_p95_length=tail,passes=(abs(delta)<=.02 and abs(tail)<=.05),
                worst=max(abs(delta)/.02,abs(tail)/.05)))
    picked=min(estimates,key=lambda x:(not x["passes"],x["worst"],x["capacity"]))
    n=picked["capacity"]
    out=ROOT/"S2_compression_matched_bpe"
    table(out/"P159S2_Compression_Matching.csv",estimates)
    tok=Tokenizer.from_file(str(d/f"bpe{n}.json"))
    spans=read(d/f"spans{n}.json")
    encoded=tok.encode_batch(["".join(map(CHAR,x["tokens"][:-1])) for x in t+v])
    bands=[]
    for attr,cut in [("nodes",(6,12)),("edges",(25,60)),("multiplicity",(2,10))]:
        store=defaultdict(list)
        for j,r in enumerate(v):
            size=(len(r["tokens"])-3*r["edges"] if attr=="nodes" else r["edges"] if attr=="edges" else
                  r["edges"]-len({tuple(sorted(u[:2])) for u in r["units"] if len(u)==3}))
            if attr=="nodes":
                from codecs153 import TOKENS,C2
                size=sum(len(u)==1 and TOKENS[u[0]] in C2.elements for u in r["units"])
            store[int(np.digitize(size,cut))].append(j)
        for k,j in sorted(store.items()):
            a=np.array([len(encoded[len(t)+i].ids)+1 for i in j])
            e=event[j]
            bands.append(dict(feature=attr,bin=k,n=len(j),bpe_mean=np.mean(a),event_mean=np.mean(e),
                             bpe_p95=np.quantile(a,.95),event_p95=np.quantile(e,.95)))
    table(out/"Compression_By_Structural_Stratum.csv",bands)
    save(d/"selected_ids.json",{r["id"]:q.ids+[len(spans)-1] for r,q in zip(t+v,encoded,strict=True)})
    save(MAN/"compression.json",dict(status="PASS" if picked["passes"] else "CLOSEST_ONLY",selected=picked,
       tokenizer=str(d/f"bpe{n}.json"),tokenizer_sha=sha(d/f"bpe{n}.json"),spans=str(d/f"spans{n}.json"),
       spans_sha=sha(d/f"spans{n}.json"),training=len(t),validation=len(v),event_mean_r=mean,event_p95=q95,
       event_mean_length=float(event.mean()),selection_leakage=False))
    print(picked,flush=True)

if __name__=="__main__":build()
