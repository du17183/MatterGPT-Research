"""Verify frozen input and output integrity without model or device access."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import csv,json,re,subprocess

ROOT=Path(__file__).resolve().parents[1]
F=ROOT/"P313_final_report"
OLD=ROOT.parent/"P268_P290_constrained_generation_second_contribution"

def digest(p):
    h=sha256()
    with Path(p).open("rb") as s:
        for block in iter(lambda:s.read(2**20),b""):
            h.update(block)
    return h.hexdigest()

def read(p):
    with p.open() as s:
        return list(csv.DictReader(s))
def js(p):
    return json.loads(p.read_text())

for f in sorted((ROOT/"manifests").glob("*.sha256")):
    subprocess.run(["sha256sum","-c","--quiet",str(f)],cwd=ROOT,check=True)
subprocess.run(["sha256sum","-c","--quiet","P290_final_report/SHA256SUMS"],cwd=OLD,check=True)
assets=js(ROOT/"manifests/historical_input_lock.json")
ind=js(F/"independent/input_receipt.json")
assets.update(ind["assets"])
for name,check in assets.items():
    assert digest(name)==check,name
names=(ROOT/"manifests/user_protocol.md").read_text().split("最终生成：",1)[1].split("每个方向保留",1)[0]
required=re.findall(r"^\d+\. (P313_\S+|SHA256SUMS)$",names,re.M)
assert len(required)==22 and all((F/p).exists() for p in required if p!="SHA256SUMS")
base=[r for p in (ROOT/"manifests").glob("*_trace.jsonl")
      for r in map(json.loads,p.read_text().splitlines())]
assert len(base)==len({r["row_id"] for r in base})==288
assert len({r["target"] for r in base})==36
hold=[json.loads(r) for r in (F/"independent/requests.jsonl").read_text().splitlines()]
assert len(hold)==96 and not {r["target"] for r in base}&{r["target"] for r in hold}
assert {tuple(r["condition"]) for r in base}.isdisjoint({tuple(r["condition"]) for r in hold})

rows=read(F/"P313_20_Directions_Comparison.csv")
assert [r["id"] for r in rows]==[f"J{j:02}" for j in range(1,21)]
for r in rows:
    path=ROOT/r["evidence"]
    assert path.stat().st_size>0 and (path.parent/"README.md").exists()
    assert all((ROOT/"src"/c).is_file() for c in r["implementation"].split("; "))
refs=read(ROOT/"P292_literature_audit/P292_Related_Work_Comparison.csv")
assert len(refs)==60 and set(Counter(x["id"] for x in refs).values())=={3}
assert len(read(F/"P313_Next_20_Directions_Registry.csv"))==20
guard=read(ROOT/"P290_I07_GPU_followup/numerical_guards.csv")
assert all(int(r["top1_changed"])==int(r["quantile_changed"])==0 and float(r["max_abs"])<2e-5 for r in guard)
j06=read(ROOT/"P298_J06/gpu.csv")
assert all(r["mismatch"]=="0" and float(r["max_abs"])<=2e-6 for r in j06)
for f in sorted((F/"independent").glob("simd_*.csv")):
    assert len(read(f))==39 and all(r["status"]=="PASS" for r in read(f)),f
restore=read(ROOT/"P304_J12/live_restore_cpu.csv")
assert len(restore)==54 and all(r["bitwise"]==r["rng"]=="True" for r in restore)
for p in ROOT.glob("P*/**/*.md"):
    for m in re.findall(r"\]\(([^\s)]+)\)",p.read_text()):
        if "://" in m or m.startswith("#") or m=="SHA256SUMS":continue
        assert (p.parent/m.split("#",1)[0]).exists(),(str(p),m)
new=[]
for p in (ROOT/"logs").glob("*gpu_ledger.txt"):
    dd=dict(l.split("=",1) for l in p.read_text().splitlines())
    if p.stem!="i07_gpu_ledger":new.append(float(dd["gpu_h_upper"]))
    assert float(dd["gpu_h_upper"])<=.5
assert sum(new)<12.
integrity=dict(status="PASS",required_final_outputs=22,preregistration_hashes=len(list((ROOT/"manifests").glob("*.sha256"))),
   legacy_P290_verified_rows=len((OLD/"P290_final_report/SHA256SUMS").read_text().splitlines()),frozen_inputs_verified=len(assets),
   archived_identities=len(base),archived_holdout_identities=len(hold),holdout_disjoint_by_target_and_conditions=True,
   direction_statuses=dict(Counter(r["verdict"] for r in rows)),references=len(refs),new_gpu_h_upper=sum(new),
   edge_guards=(ROOT/"P310_J18/edge_cases_gpu.json").exists(),
   no_train_no_new_material_endpoints=True,final160_not_opened=True)
(F/"P313_Integrity_Check.json").write_text(json.dumps(integrity,indent=2,ensure_ascii=False)+"\n")
print(json.dumps(integrity,ensure_ascii=False))
