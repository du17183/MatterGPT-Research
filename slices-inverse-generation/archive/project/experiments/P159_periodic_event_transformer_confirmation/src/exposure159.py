"""Audit historical B0 actual source identity without accessing a sealed roster."""
from collections import Counter
from pathlib import Path
from core159 import ROOT, EXP, MAN, P, read, save, sha, csv_rows, table
from prep116 import from_formula, from_counts

targets=read(MAN/"selected_targets.json")
count={x["composition"]:x["target_id"] for x in targets}
p=P[81]/"manifests/D20000_rows.json"
rows=read(p)
b0=set()
for r in rows:
    c=r["composition"]
    b0.add(from_counts(c) if isinstance(c,dict) else from_formula(c))
m=next(EXP.glob("P93_*"))
for f in (m/"src/prep.py",m/"runs/9301/test/configs/execution_lock.json"):
    assert f.is_file()
recs=[
    dict(source="B0 P93 via P82 D20000 rows",path=str(p),sha256=sha(p),compositions=len(b0),
         target_composition_overlap=len(b0&count.keys()),claim="same grouped composition broader than exact structural exposure")
]
assert len(rows)==20000
for split in ("train","val","test"):
    v=EXP.parent/f"data/splits/{split}.csv"
    cs=[]
    for r in csv_rows(v):
        from codecs153 import C2
        t=Counter(z for z in r["SLICES"].split() if z in C2.elements)
        if t:cs.append(from_counts(t))
    cs=set(cs)
    recs.append(dict(source=f"SLICES project v4 main data/{split}",path=str(v),sha256=sha(v),compositions=len(cs),
                      target_composition_overlap=len(cs&count.keys()),claim="project exposure audit, not necessarily B0 training"))
table(ROOT/"P159C_independent_targets/P159C_B0_and_v4_Exposure_Evidence.csv",recs)
save(MAN/"historical_b0_exposure.json",dict(expected_P93_source="P93 prep.py checks core82 D20000_sha256 against identity",rows=recs,
      overlap_B0_targets=[count[c] for c in sorted(b0&count.keys())],c2_disjoint_not_altered=True,sealed_inputs_accessed=False))
