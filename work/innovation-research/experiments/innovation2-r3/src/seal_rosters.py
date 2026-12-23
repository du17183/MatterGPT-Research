"""Seal enlarged independent panels before starting any R3 comparison."""
import hashlib
import json
from pathlib import Path
from random import Random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"innovation2-wave8/src"))
from rosters import eligible,key,source_row,table

LAYOUT={**{label:12 for label in ("a","b","c","d","e","f")},
        **{label:8 for label in ("g","h","i")}, "pilot":4,
        **{label:12 for label in ("j","k","l","m")}}


def main():
    wave,splits=map(Path,sys.argv[1:])
    old=set()
    for folder in sorted(wave.parent.glob("innovation2-*")):
        if folder.resolve()==wave.resolve():
            continue
        for file in sorted((folder/"config").glob("*.json")):
            obj=json.loads(file.read_bytes())
            if isinstance(obj,list):
                old.update(key(r["raw"]) for r in obj if isinstance(r,dict) and isinstance(r.get("raw"),str))
    train={key(r["SLICES"]) for r in table(splits/"train.csv")}
    val=[source_row(row,i,"val") for i,row in enumerate(table(splits/"val.csv"))]
    Random(28036791).shuffle(val)
    ready=[]
    used=set()
    for row in val:
        compound=key(row["raw"])
        if compound in old or compound in train or compound in used or not eligible(row):
            continue
        old_id=row["structure_group"]
        row["structure_group"]=old_id.replace("wave8","r3",1)
        used.add(compound)
        ready.append(row)
        if len(ready)==sum(LAYOUT.values()):
            break
    assert len(ready)==sum(LAYOUT.values()),(len(ready),sum(LAYOUT.values()))
    state={}
    offset=0
    for label,count in LAYOUT.items():
        path=wave/"config"/f"roster-{label}.json"
        content=json.dumps(ready[offset:offset+count],indent=2)+"\n"
        if path.exists():
            assert path.read_text()==content,path
        else:
            path.write_text(content)
        state[label]=dict(n=count,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        offset+=count
    (wave/"config/roster-seal.json").write_text(json.dumps(dict(
        seed=28036791,panels=state,split="restored validation",selection_uses_outputs=False,
        previous_experiment_composition_intersection=0,train_composition_intersection=0,
        between_panel_composition_intersection=0,previous_compositions_excluded=len(old),
        split_hash={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(splits.glob("*.csv"))},
    ),indent=2)+"\n")


if __name__=="__main__":
    main()
