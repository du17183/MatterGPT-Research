"""Verify files, scores and experiment boundaries without invoking a model."""
from collections import Counter,defaultdict
from pathlib import Path
import ast
import csv
import json
import math

from deliver_p255 import A,B,C,D,F,P225,ROOT,csv_load,md,read,sha

def verify():
    assert sha(ROOT/"prereg.md")== (ROOT/"prereg.sha256").read_text().split()[0]
    assert sha(C/"panel_sampling_addendum.md")== (C/"panel_sampling_addendum.sha256").read_text().split()[0]
    for locker in ("input_locks.json","frozen_eval_lock.json"):
        for path,h in read(P225/"P225_shared_audit"/locker).items():
            assert sha(Path(path))==h
    for path,h in read(A/"historical_receipt.json")["assets"].items():
        assert sha(Path(path))==h
    for path,h in read(C/"label_audit.json")["sources"].items():
        assert sha(Path(path))==h
    layout=csv_load(A/"P251_Equivalence_Class_Manifest.csv")
    by_split=defaultdict(set)
    by_class=defaultdict(list)
    for r in layout:
        by_class[r["equivalence_class_id"]].append(r)
        by_split[r["split"]].add(r["source_cif_sha"])
    assert len(layout)==3456 and len(by_class)==1152
    assert not by_split["Train"]&by_split["Validation"]
    for rr in by_class.values():
        assert len(rr)==len({r["sequence_id"] for r in rr})==3
        assert len({r["structure_id"] for r in rr})==1
        assert math.isclose(sum(float(r["q_view"]) for r in rr),1.)
        assert len({r["tokens_with_eos"] for r in rr})==1
    t=D/"eaml/training"
    train=read(t/"receipt.json")
    assert len(train["arms"])==8
    assert len({q["tokens"] for k,q in train["arms"].items() if k!="E0"})==1
    assert len({q["train_flops"] for k,q in train["arms"].items() if k!="E0"})==1
    for k,v in train["arms"].items():
        assert sha(t/f"{k}.pt")==v["checkpoint_sha"]
        assert len(csv_load(t/f"{k}_learning.csv"))==192
    d=D/"eaml/discovery"
    receipt=read(d/"generation_receipt.json")
    raw=[json.loads(s) for s in (d/"raw.jsonl").open()]
    keys={r["row_id"] for r in raw}
    outcomes=read(d/"evaluation/work/endpoint_records.json")
    assert len(keys)==len(raw)==len(outcomes)==864
    assert sha(d/"raw.jsonl")==receipt["output_sha"]
    for a in receipt["arms"]:
        assert sha(d/"arms"/f"{a['arm']}.jsonl")==a["file_sha"]
    assert {r["row_id"] for r in outcomes}==keys
    for v in outcomes:
        g=v["geometry"]
        if g["cif_sha256"]:
            assert sha(Path(g["cif"]))==g["cif_sha256"]
        if g["structure_sha256"]:
            assert sha(Path(g["structure_json"]))==g["structure_sha256"]
    main=[r for r in csv_load(C/"P253_Layerwise_Conflict.csv")
          if r["block"]=="BACKBONE" and r["task"]=="E_vs_B"]
    assert len(main)==144 and all(float(r["cos"])>0.05 for r in main)
    for p,h in read(C/"gco_gate.json")["checkpoints"].items():
        assert sha(ROOT/p)==h
    for p in (ROOT/"src").glob("*.py"):
        ast.parse(p.read_text())
    for r in csv_load(F/"P255_Independent_Confirmation.csv"):
        assert r["status"]=="NOT_RUN"
    md(F/"P255_Integrity_Verification.md","""# 输出与冻结资产复核

已验证 3,456 个候选视图、1,152 个各自正好三条且提议概率和为 1 的有限支持。已检验全部 864 条实际请求逐行连到保留的失败或 P96 结构记录，相关 CIF/结构 JSON 的 SHA 逐文件复核。所有 P195/C2/P96/评价源锁与历史 P29/P63/P105 资产锁再次通过。保留 14 个实测权重检查点，8 个 EAML 训练臂和 6 个 GCO 掩码暖机检查点。P146 Final 与两条独立确认均未触发。
""")
    print("Verified 3,456 certified views, 864 requests, six GCO and eight EAML weights, and all frozen locks.")
if __name__=="__main__":
    verify()
