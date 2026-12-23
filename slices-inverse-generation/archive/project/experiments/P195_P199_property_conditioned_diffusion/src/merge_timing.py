import json
from conditional import D
from data189 import dump,sha
source=["p198_time","p198_time_complement"]
a=[]
checks={}
for tag in source:
    p=D/tag/"raw.jsonl"
    r=json.loads((p.parent/"generation_receipt.json").read_text())
    assert r["output_sha"]==sha(p)
    a.extend(json.loads(line) for line in p.open())
    checks[tag]=r
assert len(a)==864 and len(a)==len({r["row_id"] for r in a})
assert all(len({(r["axis"],r["phase"]) for r in a if r["comp_group"]==c})==9
           for c in {r["comp_group"] for r in a})
d=D/"p198_time_all"
d.mkdir()
p=d/"raw.jsonl"
with p.open("x") as o:
    for r in a:
        o.write(json.dumps(r,allow_nan=False)+"\n")
dump(d/"generation_receipt.json",dict(requests=len(a),output_sha=sha(p),sources=checks))
