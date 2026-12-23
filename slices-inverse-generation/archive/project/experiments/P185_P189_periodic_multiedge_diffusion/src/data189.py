"""Lossless active-pair channel representation and disjoint evaluation targets."""
from itertools import product, combinations_with_replacement
from collections import Counter
from pathlib import Path
import csv
import hashlib
import json
import numpy as np
from codec184 import read_rows, edges, dump, sha, write_csv
from codec184 import ROOT as OLD

ROOT=Path(__file__).resolve().parents[1]
P185=ROOT/"P185_multiedge_dependency_audit"
D=ROOT/"data"
VIEW=OLD/"P184_independent_generation"
GAINS=tuple(product((-1,0,1),repeat=3))
GID={g:i for i,g in enumerate(GAINS)}
PAIRS=tuple((u,v) for v in range(20) for u in range(v+1))
PID={p:i for i,p in enumerate(PAIRS)}
SIDES=np.array(PAIRS,dtype=np.int64)


def stable(*xs):
    return hashlib.sha256(json.dumps(xs,sort_keys=True).encode()).hexdigest()


def seed(*xs):
    return int(stable(*xs)[:15],16)


def group_permutation(n):
    return np.random.default_rng(seed("frozen random grouping",n)).permutation(n*(n+1)//2*27)


def prepare():
    q=OLD/"data/graphs.npz"
    cfg=json.loads((OLD/"data/domain.json").read_text())
    assert sha(q)==cfg["tensor_sha"]
    raw=np.load(q)
    rows=list(read_rows())
    x=raw["raw"]
    g=np.zeros((len(x),len(PAIRS),27),dtype=np.bool_)
    cnt=Counter()
    for i,(r,xi) in enumerate(zip(rows,x,strict=True)):
        a=edges(r)
        encoded=[(PID[u,v],GID[t]) for u,v,t in a]
        for (u,v,t),(p,j) in zip(a,encoded,strict=True):
            assert PAIRS[p]==(u,v) and GAINS[j]==t and not g[i,p,j]
            g[i,p,j]=True
            cnt["self_zero"]+=u==v and t==(0,0,0)
            cnt["signed_self"]+=u==v
        assert len(a)==int(g[i].sum())
        decoded=sorted((int(u),int(v),int(tx),int(ty),int(tz)) for u,v,tx,ty,tz in xi if u>=0)
        assert decoded==sorted((u,v,*t) for u,v,t in a)
    cfg.update(pairs=len(PAIRS),channels=27,counts=cnt)
    np.savez_compressed(D/"channels.npz",atoms=raw["nodes"],graph=np.packbits(g,axis=-1))
    cfg["channel_sha"]=sha(D/"channels.npz")
    dump(D/"domain.json",cfg)
    older={r["composition"] for r in csv.DictReader((VIEW/"P184_Discovery_Targets.csv").open())}
    val=[]
    registered=set()
    for item in sorted((i for i in cfg["indices"]["Validation"]),key=lambda i:stable("p189 validation",rows[i]["id"])):
        if rows[item]["composition"] not in registered:
            registered.add(rows[item]["composition"])
            val.append(item)
            if len(val)==24:
                break
    panel=[]
    used=set(older)
    for i in sorted(cfg["indices"]["Calibration"],key=lambda i:stable("p189 holdout",rows[i]["id"])):
        r=rows[i]
        if r["composition"] in used:
            continue
        used.add(r["composition"])
        panel.append(i)
        if len(panel)==128:
            break
    assert len(panel)==128 and len(val)==24
    dump(D/"panels.json",dict(Validation=val,Discovery=panel[:64],Confirmation=panel[64:]))
    write_csv(D/"panel_manifest.csv",[dict(phase=phase,**{k:rows[i][k] for k in ("id","composition","CIF_sha","tuple_sha")},
        row_index=i) for phase,ii in (("Validation",val),("Discovery",panel[:64]),("Confirmation",panel[64:])) for i in ii])
    print("COPY",len(rows),cfg["counts"],flush=True)
if __name__=="__main__":
    prepare()
