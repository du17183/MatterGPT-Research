"""Index every registered phase and verify the concrete dependencies before use."""
from collections import Counter
from core166 import *

index=csv_rows(P[147]/"manifests/P0_P146_directory_index.csv")
original={r["path"]:r for r in index}
for base in (EXP,DXL/"experiments"):
    for p in sorted(base.iterdir()):
        if not p.is_dir() or p==ROOT:
            continue
        m=re.search(r"(?:^P|_p)(\d+)",p.name)
        if not m or int(m[1])>159:
            continue
        s=str(p)
        if s not in original:
            original[s]=dict(path=s,phase=int(m[1]),root=str(base),note="newly inventoried")
rows=[]
for name,x in sorted(original.items(),key=lambda a:(int(a[1]["phase"] or -1),a[0])):
    base=Path(name)
    if not base.is_dir():
        rows.append(dict(path=name,phase=x["phase"],status="NOT_FOUND"))
        continue
    decision=Path(x["decision_file"]) if x.get("decision_file") else None
    if not decision or not decision.is_file():
        found=sorted(list(base.glob("*Decision.md"))+list(base.glob("reports/*[Dd]ecision.md")))
        decision=found[0] if found else None
    archive=base/"SHA256SUMS"
    files=entries(base) if archive.is_file() else {}
    checkpoint_n=sum(n.endswith((".ckpt",".pt",".safetensors",".pth")) for n in files)
    source_n=sum(n.endswith((".py",".sh",".jl")) for n in files)
    config_n=sum(n.endswith((".json",".yaml",".yml",".toml")) and any(t in n.lower() for t in ("lock","config","manifest")) for n in files)
    if decision:
        excerpt=next((l.strip() for l in decision.read_text(errors="replace").splitlines()
                      if l.strip() and not l.startswith(("#","|","-"))),"")[:260]
    else:
        excerpt=""
    rows.append(dict(path=name,phase=x["phase"],status="INVENTORIED",decision=str(decision or ""),
        decision_sha=sha(decision) if decision else "",decision_excerpt=excerpt,archive_entries=len(files),
        source_entries=source_n,configuration_entries=config_n,checkpoint_entries=checkpoint_n))
table(MAN/"P0_P159_Historical_Index.csv",rows)
a=[]
for name,(base,relative,pol) in COHORTS.items():
    for f in ("generated.json","pools.json"):
        p=checked(base,relative+"/"+f)
        a.append(dict(scope=name,path=str(p),sha256=sha(p),status="CHECKED_AGAINST_FROZEN_SHA"))
for base,rel in [
    (P[147],"data/codec_rows.jsonl.gz"),(P[147],"manifests/codec_training_data_identity.json"),
    (P[108],"inference/scheduler_config.json"),(P[108],"inference/scheduler_interface.py"),
    (P[96],"src/matrix_solver.py"),(P[96],"src/reconstruction_backend.py"),
    (P[111],"src/select111.py"),(P[124],"src/gauge124.py"),
    (PS,"S5_end_to_end_pipeline/P96_Worker_Job_Receipts.csv"),(PS,"P159S_End_to_End_Timing.csv"),
]:
    p=checked(base,rel)
    a.append(dict(scope="mechanism",path=str(p),sha256=sha(p),status="CHECKED_AGAINST_FROZEN_SHA"))
for p in (P10/"src/voltage_graph.py",EXP/"P30_constrained_curriculum/src/mask30.py",PROJ/"p15_20261122/src/constraints.py"):
    a.append(dict(scope="frozen_implementation",path=str(p),sha256=sha(p),status="PINNED"))
f=read(P[147]/"manifests/frozen_dependencies.json")["frozen_sources"]
assert all(sha(x)==h for x,h in f.items())
b=read(P[108]/"inference/scheduler_config.json")
for k,z in b["files"].items():
    p=(P[108]/z).resolve()
    recorded=b["training_contract_sha256"] if k=="training" else b["service"][({"c2":"c2_source"}.get(k,k))+"_sha256"]
    assert sha(p)==recorded
    a.append(dict(scope="P108_B2",path=str(p),sha256=recorded,status="CHECKED_AGAINST_FROZEN_CONFIG"))
table(MAN/"Frozen_Input_Identity.csv",a)
save(MAN/"history_receipt.json",dict(status="PASS",indexed=len(rows),with_decision=sum(bool(r.get("decision")) for r in rows),
    with_archive=sum(bool(r.get("archive_entries")) for r in rows),pinned_dependencies=len(a),
    old_final_payload_read=False,scope="Registry and closure reports inventoried; directly used data, code and checkpoints authenticated",
    unverified_historical_assets="Other old recursively indexed payloads not rehashed individually"))
print("Historical inventory",len(rows),"direct input pins",len(a),flush=True)
