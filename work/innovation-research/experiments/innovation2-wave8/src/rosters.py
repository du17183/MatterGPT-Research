"""Seal newly held-out compositions before timing any candidate."""
from argparse import ArgumentParser
from collections import Counter
import csv
from functools import reduce
from hashlib import sha256
import json
from math import gcd
from pathlib import Path
from random import Random
import re

ELEMENT=re.compile(r"[A-Z][a-z]?")


def key(spec):
    tally=Counter(x for x in spec.split() if ELEMENT.fullmatch(x))
    common=reduce(gcd,tally.values(),0)
    return tuple(sorted((name,n//common) for name,n in tally.items()))


def table(path):
    with path.open() as source:
        return list(csv.DictReader(source))


def source_row(raw,ordinal,kind):
    compound=key(raw["SLICES"])
    return dict(structure_group=f"wave8-{kind}-{ordinal}",composition=" ".join(e for e,_ in compound),
                property=float(raw["formation_energy_per_atom"]),phase=raw["crystal_system"],
                gap=float(raw["band_gap"]),raw=raw["SLICES"],line=ordinal,split=kind)


def eligible(row):
    return len(key(row["raw"]))>1 and 22<=len(row["raw"].split())<=400 and -3.5<row["property"]<.25


def main():
    p=ArgumentParser()
    p.add_argument("wave",type=Path)
    p.add_argument("splits",type=Path)
    a=p.parse_args()
    repo=a.wave.parent
    train={key(row["SLICES"]) for row in table(a.splits/"train.csv")}
    old=set()
    for folder in sorted(repo.glob("innovation2-wave*")):
        if folder.resolve()==a.wave.resolve():
            continue
        for file in sorted((folder/"config").glob("*.json")):
            rows=json.loads(file.read_bytes())
            if isinstance(rows,list):
                old.update(key(row["raw"]) for row in rows if isinstance(row,dict) and isinstance(row.get("raw"),str))
    stage=set()
    seals={}
    for split,layout,seed in (("test",(("a",7),("b",7),("c",7)),1000362),
                              ("val",(("pilot",4),("d",7),("e",7),("f",7),("g",7),("h",7),("i",7),
                                       ("j",7),("k",7),("l",7)),1000363)):
        rows=[source_row(row,i,split) for i,row in enumerate(table(a.splits/(split+".csv")))]
        Random(seed).shuffle(rows)
        prospective=[]
        for row in rows:
            cmp=key(row["raw"])
            if cmp in train or cmp in old or cmp in stage or not eligible(row):
                continue
            stage.add(cmp)
            prospective.append(row)
            if len(prospective)==sum(count for _,count in layout):
                break
        assert len(prospective)==sum(count for _,count in layout),(split,len(prospective))
        start=0
        for tag,count in layout:
            f=a.wave/"config"/f"362-roster-{tag}.json"
            content=json.dumps(prospective[start:start+count],indent=2)+"\n"
            if f.exists():
                if f.read_text()!=content:
                    raise RuntimeError(f"Previously sealed roster changed: {f}")
            else:
                f.write_text(content)
            seals[tag]=dict(split=split,count=count,sha256=sha256(f.read_bytes()).hexdigest())
            start+=count
    audit=dict(rosters=seals,train_overlap=0,previous_wave_overlap=0,between_panels_overlap=0,
               split_source_sha={s:sha256((a.splits/(s+".csv")).read_bytes()).hexdigest()
                                 for s in ("train","test","val")})
    (a.wave/"raw/roster-seals.json").write_text(json.dumps(audit,indent=2)+"\n")


if __name__=="__main__":
    main()
