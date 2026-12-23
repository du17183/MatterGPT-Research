"""Produce descriptive length/parameter and archived training cost tables."""
from collections import defaultdict
import numpy as np
from core159 import P153, P158, ROOT, MAN, read, save, table, csv_rows, gzip_rows, sha

S=ROOT/"P159G_training_and_complexity"
rows=list(csv_rows(ROOT/"P159A_architecture_and_encoding/P159A_Roundtrip_Results.csv"))
by=defaultdict(list)
for r in rows:
    by[r["split"]].append(r)
by["all"]=rows
length=[]
for split,rs in by.items():
    for f in ("raw","bpe","event","edges","nodes"):
        z=np.array([int(r[f]) for r in rs])
        length.append(dict(split=split,unit=f,records=len(rs),mean=z.mean(),p50=np.median(z),p95=np.quantile(z,.95),
                           p99=np.quantile(z,.99),maximum=z.max()))
    length.append(dict(split=split,unit="raw_words_per_event_unit",records=len(rs),
        mean=sum(int(r["raw"]) for r in rs)/sum(int(r["event"]) for r in rs),p50=None,p95=None,p99=None,maximum=None))
past=[]
for a in ("bpe","event"):
    wo=P158/"data/extended_codec"
    rows0=list(csv_rows(wo/f"{a}_learning.csv"))
    for r in rows0:
        extra=int(r["additional_epochs"])
        if extra not in (0,4,8,12,16):continue
        s=float(r["train_wall_s"])
        past.append(dict(arm=a,added_epochs=extra,structures=int(r["exposure"]),raw_word_exposure=int(r["raw_tokens"]),
                    backbone_units=int(r["backbone_units"]),padded_positions=int(r["padded_positions"]),training_s=s,
                    approx_FLOP=int(r["estimated_train_flops"]),sequence_nll=float(r["sequence_nll"]),
                    structures_per_s=int(r["exposure"])/s if s else None,
                    raw_words_per_s=int(r["raw_tokens"])/s if s else None,source="P158 history, not a P159 GPU measurement"))
table(S/"P159G_Sequence_Length_Analysis.csv",length)
table(S/"P159G_Training_FLOPs_Comparison.csv",past)
table(ROOT/"P159A_architecture_and_encoding/P159A_Model_Parameter_Comparison.csv",
      [dict(arm=k,path=v["path"],sha256=v["sha256"],parameters=v.get("parameters"),
            trainable=v.get("parameters"),kind=v["kind"],width=v.get("architecture",{}).get("width"),
            layers=v.get("architecture",{}).get("layers"),heads=v.get("architecture",{}).get("heads"),
            FFN=v.get("architecture",{}).get("ff"),context=v.get("architecture",{}).get("context"))
       for k,v in read(MAN/"frozen_baselines.json").items()])
