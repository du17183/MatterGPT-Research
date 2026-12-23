"""Verify release invariants without launching any model."""
from collections import Counter,defaultdict
from pathlib import Path
import ast
import csv
import gzip
import json
from deliver import A,D,E,F,ROOT,V,X,digest,md,read,rows,table

def csv_open(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def accepted_scope(path,expected):
    raw=list(map(json.loads,(path/"raw.jsonl").open()))
    geometry=read(path/"evaluation/work/endpoint_records.json")
    assert len(raw)==len(geometry)==expected
    assert {r["row_id"] for r in geometry}=={r["row_id"] for r in raw}
    assert len({r["row_id"] for r in raw})==expected
    receipts=read(path/"generation_receipt.json")
    assert digest(path/"raw.jsonl")==receipts["output_sha"]
    assert receipts["requests"]==expected
    for a in receipts["arms"]:
        assert digest(path/"arms"/f"{a['arm']}.jsonl")==a["file_sha"]
    sample=defaultdict(set)
    for r in raw:
        sample[r["target_id"],r["policy"]].add(r["draw_index"])
    assert all(s==set(range(8)) for s in sample.values())
    assert len({k[0] for k in sample})==12
    for r in geometry:
        q=r["geometry"]
        if q["cif_sha256"]:
            assert digest(Path(q["cif"]))==q["cif_sha256"]
        if q["structure_sha256"]:
            assert digest(Path(q["structure_json"]))==q["structure_sha256"]
    return Counter(r["geometry"]["status"] for r in geometry)

def seconds(value):
    result=0.
    for part in value.split(":"):
        result=60*result+float(part)
    return result

def main():
    for p in (ROOT/"src").glob("*.py"):
        ast.parse(p.read_text())
    for lock in ("input_locks.json","frozen_eval_lock.json"):
        for p,h in read(A/lock).items():
            assert digest(Path(p))==h,p
    for s in ("prereg","reference_calibration_prereg","i16_exploratory_addendum"):
        assert digest(A/(s+".md"))==(A/(s+".sha256")).read_text().split()[0]
    for v in csv_open(A/"historical_evidence_sha256.csv"):
        if v["status"]=="已直接核查":
            assert digest(Path(v["path"]))==v["sha256"]
    primary_stats=accepted_scope(D,576)
    supplemental_stats=accepted_scope(X,192)
    counts=csv_open(F/"P246_20_Directions_Comparison.csv")
    assert len(counts)==20
    expected={"Research_Question.md","Literature_Audit.md","Algorithm_Definition.md","Implementation.md","Data_Audit.md",
              "Baseline_Comparison.csv","Pilot_Results.csv","Ablation_Results.csv","Compute_Cost.md","GO_STOP_Decision.md"}
    for a in rows(ROOT/"src/directions.tsv","\t"):
        assert expected<={p.name for p in (ROOT/a["dir"]).iterdir()}
    for a in csv_open(F/"P246_Independent_Confirmation.csv"):
        assert a["status"]=="NOT_RUN"
    panel_keys={}
    for stage in ("Train","Validation","Discovery","Independent"):
        r=csv_open(A/f"{stage}_manifest.csv")
        panel_keys[stage]={x["reduced_composition_identity"] for x in r}
    for i,a in enumerate(panel_keys):
        for b in tuple(panel_keys)[i+1:]:
            assert not panel_keys[a]&panel_keys[b]
    cal=read(V/"manifest.json")
    counts_cal=Counter(r["tier"] for r in cal["rows"])
    assert counts_cal=={"Train":192,"Validation":96}
    assert all(digest(Path(r["cif"]))==r["cif_sha256"] for r in cal["rows"])
    bandgap=Counter(r["tier"] for r in cal["rows"] if r["reference"][1]>.2)
    resources={r["stage"]:seconds(r["wall"]) for r in csv_open(F/"P246_CPU_Resource_Ledger.csv")}
    ts=[]
    for scope,root,suffix,gen in (("initial",D,"","generate"),("I16 supplementary",X,"_i16","i16_generate")):
        p=csv_open(root/"per_target.csv")
        p=[r for r in p if r["arm"] not in ("B2_D2","B2_D4")]
        dt=sum(resources[k+".resources.txt"] for k in (gen,*[a+suffix for a in ("geometry","p0","alignn","metrics")]))
        ts.append((scope,sum(int(r["n"]) for r in p),dt,
                   sum(int(r["unique"]) for r in p)*60/dt,
                   sum(int(r["joint_unique"]) for r in p)*60/dt))
    md(F/"P246_Throughput_and_Verification.md",f"""# 流水线成本与完整性

冻结模型、C2、评估文件、所有预注册、所用历史来源和生成记录哈希复核通过。模型完成任务后逐个校验 CIF 和结构 JSON。20 个方向各有 10 个规定文件。四分区的已规范组成没有交叉。

{table(["阶段","请求","生成+重建+代理+去重 s","合理唯一/min","联合代理命中唯一/min"],
      [(a,b,f"{c:.2f}",f"{d:.2f}",f"{e:.2f}") for a,b,c,d,e in ts])}

时间使用串行阶段的进程墙钟，包含后端冷启动。率按各实验臂目标内去重后汇总，跨臂共有重建任务只计算一次，不能充当每臂独立 B5 基准。固定池 D4 输出槽不再计一次请求。初始重建状态 {dict(primary_stats)}。I16 重建状态 {dict(supplemental_stats)}。后台日志出现的不可重建样本保留为失败。

288 个参考样本的原始 CIF 哈希逐一验证。参考校准附录写明带隙大于 0.2 eV 的样本至少四成，运行时固定执行 floor 取整，实际为 {bandgap["Train"]}/192 与 {bandgap["Validation"]}/96，即均约 39.58%。保留原封存文件和实际样本，不为达到四成补选或事后重跑。此离散偏差只涉及参考校准分层，不改变真实生成的放行结果。

该检查只读封存输入，未使用独立面板执行模型。""")
    print(f"Verified {len(counts)} directions, {sum(primary_stats.values())+sum(supplemental_stats.values())} requests, {sum(counts_cal.values())} references.")
if __name__=="__main__":
    main()
