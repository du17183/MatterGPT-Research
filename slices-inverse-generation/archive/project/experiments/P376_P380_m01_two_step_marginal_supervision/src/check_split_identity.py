"""Inspect available P27 split metadata without reading sealed P146 material."""
from collections import Counter
import csv
from functools import reduce
import json
from math import gcd
from pathlib import Path

OUT=Path(__file__).resolve().parents[1]
SOURCE=OUT.parent/"P27_pretrain_transfer/data_manifest"
P=OUT/"P376_stratified_probability_validation"
ELEMENTS=set("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og".split())


def comp(text):
    words=text.split()
    stop=next(i for i,w in enumerate(words) if w.isdecimal())
    count=Counter(w for w in words[:stop] if w in ELEMENTS)
    divisor=reduce(gcd,count.values())
    return tuple(sorted((v,n//divisor) for v,n in count.items()))


def source(which):
    with (SOURCE/f"A_{which}.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    with (P/"P376_Prefix_Manifest.csv").open(newline="") as f:
        p=list(csv.DictReader(f))
    keys=("Group_ID","Material_ID","CIF_SHA256","SLICES")
    splits={name:source(name) for name in ("train","val","test")}
    labels={}
    for name in ("val","test"):
        rr=splits[name]
        shared={k:len({r[k] for r in splits["train"]}&{r[k] for r in rr}) for k in keys}
        shared["reduced_composition"]=len({comp(r["SLICES"]) for r in splits["train"]}&{comp(r["SLICES"]) for r in rr})
        labels[name]=shared
    assert all(v["Group_ID"]==v["Material_ID"]==v["CIF_SHA256"]==v["SLICES"]==0 for v in labels.values())
    summary=dict(cohorts={n: len(v) for n,v in splits.items()}, overlap_train_with=labels,
        selected_unique_reduced_compositions=len({comp(r["original_slices"]) for r in p}))
    (P/"p27_split_identity.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(summary)


if __name__=="__main__":
    main()
