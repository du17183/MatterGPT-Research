"""Exact k-center comparison and public WBM revision matching."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
import csv
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist


def read(p):
    return json.loads(p.read_bytes())


def write(path,rows):
    with path.open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def farthest_first(d,k):
    chosen=[0]
    cover=d[0].copy()
    for _ in range(k-1):
        i=next(i for i in np.argsort(-cover,kind="stable") if i not in chosen)
        chosen.append(i)
        np.minimum(cover,d[i],out=cover)
    return chosen


def scan(root,out):
    rows=[]
    for folder in sorted(root.glob("pool*")):
        pairs=read(folder/"pools.json")[0]
        selected=read(folder/"pipeline_result.json")["pools"][0]["selected_ids"]
        x=np.load(folder/"fingerprints.npz")
        rows_by_id={r["id"]:r for r in pairs["rows"] if r["valid"] and r["fingerprint"]}
        by_hash={str(z):i for i,z in enumerate(x["structure_sha"])}
        features=[]
        ids=[]
        for key,r in rows_by_id.items():
            if r["geom_sha"] not in by_hash:
                continue
            i=by_hash[r["geom_sha"]]
            value=np.r_[x["rdf"][i],x["angles"][i]]
            value=value/max(1e-10,np.linalg.norm(value))
            features.append(value)
            ids.append(key)
        if not ids:
            continue
        d=cdist(np.asarray(features),np.asarray(features),metric="euclidean")
        k=min(3,len(ids))
        def radius(sel):
            return float(np.min(d[sel],axis=0).max())
        a=farthest_first(d,k)
        opt=min((radius(list(i)),list(i)) for i in combinations(range(len(ids)),k))
        assert radius(a)<=2*opt[0]+1e-10
        prev=[ids.index(z) for z in selected if z in ids]
        rows.append(dict(pool=folder.name,points=len(ids),slots=k,d4_slots_in_scope=len(prev),exact_optimal_radius=opt[0],
                         farthest_first_radius=radius(a),d4_radius=radius(prev) if prev else None,
                         farthest_first_ratio=radius(a)/opt[0] if opt[0]>1e-12 else None,
                         scope="RDF + angle features on exact prior valid output; no new endpoint or stability claim"))
    write(out/"086_kcenter.csv",rows)


def compare(old,new,out):
    def load(p):
        with gzip.open(p,"rt") as f:
            fil=csv.DictReader(f)
            return {r["material_id"]:r for r in fil}
    a,b=load(old),load(new)
    z=Counter()
    norm=lambda s:(s or "").strip().lower()
    fields=("protostructure_spglib","unique_prototype")
    for mid in a.keys()&b.keys():
        for field in fields:
            x,y=norm(a[mid].get(field)),norm(b[mid].get(field))
            if not x or not y:
                label="missing"
            else:
                label="same" if x==y else "different"
            z[field,label]+=1
    rows=[dict(column=k,comparison=v,rows=n) for (k,v),n in sorted(z.items())]
    if rows:
        write(out/"088_snapshot_columns.csv",rows)
    (out/"088_scope.json").write_text(json.dumps(dict(version_2023_sha256=hashlib.sha256(old.read_bytes()).hexdigest(),
        version_2026_sha256=hashlib.sha256(new.read_bytes()).hexdigest(),old_count=len(a),
        new_count=len(b),same_material_ids=len(a.keys()&b.keys()),
        scope="Public WBM metadata version comparison, not novelty for generated targets or certification of Alex-20"),indent=2)+"\n")


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("stage",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--old",type=Path)
    p.add_argument("--new",type=Path)
    a=p.parse_args();a.out.mkdir(parents=True)
    scan(a.stage,a.out)
    if a.old and a.new:
        compare(a.old,a.new,a.out)
