"""Open the archived target holdout only after the registered selection is sealed."""
from pathlib import Path
from collections import Counter
import csv,json
from lab268 import register,KEYS,C2,TOKENS,WINDOW,Masks,cloned,new_state,CP,sha
from model_pilots import traces
from hashlib import sha256

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/"P313_final_report/independent"
assert sha(ROOT/"manifests/confirmation.md")==(ROOT/"manifests/confirmation.sha256").read_text().split()[0]
d,assets=register("held",KEYS)
raw=[json.loads(line) for line in (d/"raw.jsonl").read_text().splitlines()]
rows=[r for r in raw if r["arm"]=="B1"]
assert len(rows)==96 and len({r["target_id"] for r in rows})==12
assert all(r["checkpoint_sha"]==sha(CP) for r in rows)
older={r["target"] for s in ("dev","val","disc") for r in traces(s)}
assert not older & {r["target_id"] for r in rows}
m=Masks(C2)
ph={"atoms":1,"edge":2,"second":3,"image":4,"ended":5}
assert len(m.index_ids)==20
target_cases={}
info=[]
def vector(st):
    return [ph[st.phase],st.n,-1 if st.u is None else st.u,-1 if st.v is None else st.v,st.coverage_bits]
for r in rows:
    t=r["target_id"]
    group=target_cases.setdefault(t,[])
    st=new_state()
    for i,token in enumerate(r["tokens"]+([m.eos] if r["terminal"]=="EOS" else [])):
        budget=WINDOW-i
        a=m.allowed_ids(st,budget)
        if token not in a:
            assert not r["c2_pass"]
            break
        moved=cloned(st);moved.append(TOKENS[token])
        if st.phase in ph and moved.phase in ph:
            packed=sum(1<<j for j in set(a))
            group.append([*vector(st),budget,token,*vector(moved),int(st.phase=="image"),
                          *[(packed>>(j*32))&0xffffffff for j in range(6)]])
        st=moved
    info.append(dict(row_id=r["row_id"],target=t,tokens=r["tokens"],sampling_seed=r["sampling_seed"],
          condition=[float(r["condition"]["formation_energy_per_atom"]),float(r["reference_gap"])], checkpoint=r["checkpoint_sha"]))
for j,(target,cases) in enumerate(sorted(target_cases.items())):
    with (PATH/f"simd_{j:02}.wire").open("x") as out:
        for row in ([len(m.atom_ids),len(m.edge_ids),m.eos],m.atom_ids,m.edge_ids,m.index_ids,[len(cases)],*cases):
            out.write(" ".join(map(str,row))+"\n")
(PATH/"input_receipt.json").write_text(json.dumps(dict(assets=assets,n_rows=len(rows),
                     n_targets=len(target_cases),states=sum(map(len,target_cases.values())),
                     target_order=sorted(target_cases)),indent=2)+"\n")
with (PATH/"requests.jsonl").open("x") as f:
    for r in info:f.write(json.dumps(r)+"\n")
