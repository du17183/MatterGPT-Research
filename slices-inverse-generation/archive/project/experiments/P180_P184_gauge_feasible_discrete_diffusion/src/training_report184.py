import csv
import json
import re
from codec184 import ROOT, dump, write_csv, sha

P=ROOT/"P183_gpu_training"
arms=("B1","B2")
details=[]
configs={}
for arm in arms:
    model=P/f"{arm}_18001_gpu_config.json"
    config=json.loads(model.read_text())
    data=P/f"{arm}_18001_gpu_training.csv"
    track=list(csv.DictReader(data.open()))
    for row in track:
        p=P/row["checkpoint"]
        row.update(arm=arm,training_seed=18001,checkpoint_sha=sha(p) if row["checkpoint"] else "")
    write_csv(P/("P183_Fixed_Representative_Training.csv" if arm=="B1" else "P183_Expanded_Support_Training.csv"),track)
    details.extend(track)
    configs[arm]=config
dump(P/"P183_Training_Configuration.json",configs)
write_csv(P/"P183_Training_Learning_Curves.csv",[row for row in details if row["stage"]=="train"])
write_csv(P/"P183_Overfit_Test_Results.csv",[row for row in details if row["stage"]!="train"])
cols=("arm","step","eval_loss","event_accuracy","masked_edges","status_accuracy","checkpoint_sha")
write_csv(P/"P183_Denoising_Accuracy.csv",[{k:row[k] for k in cols} for row in details if row["stage"]=="train"])
write_csv(P/"P183_Seed_Comparison.csv",[
    dict(seed=18001,arm="B1/B2",status="COMPLETE",note="6000 steps; see same-update transfer curves"),
    dict(seed=18002,arm="B1/B2",status="NOT_RUN",note="mechanism did not clear primary quality comparison against B1")])
write_csv(ROOT/"P184_Training_Learning_Curves.csv",[row for row in details if row["stage"]=="train"])
receipts=[]
for group,gpu,status in (("B1-18001",1,"PASS"),("B2-18001",5,"PASS"),("validation_load_failed",1,"FAILED_SETUP"),("validation",1,"PASS"),("discovery",1,"PASS")):
    text=(ROOT/"logs"/(group+".host.log")).read_text()
    p0=float(re.search(r"(?m)^hold_start=([.0-9]+)",text)[1])
    p1=float(re.search(r"(?m)^hold_end=([.0-9]+)",text)[1])
    device=re.search(rf"(?m)^{gpu}, (GPU-[^,]+)",text)[1]
    receipts.append(dict(stage=group,host="compute-1",gpu=gpu,uuid=device,status=status,
                         hold_seconds=p1-p0,GPU_hours=(p1-p0)/3600))
write_csv(P/"GPU_Ledger.csv",receipts)
p={arm:configs[arm]["params"] for arm in arms}
body=["# 训练用量","",f"B1/B2 各 {p['B1']:,} 参数和 6,000 次更新，每次 32 个随机抽取的结构。训练阶段各 192,000 次结构曝光，约 9.84 个等效 epoch。32/128 小队另计各 17,920 次曝光。"]
for arm in arms:
    t=[r for r in details if r["arm"]==arm and r["stage"]=="train"][-1]
    body.append(f"- {arm} 完整学习曲线末点验证 loss={float(t['eval_loss']):.4f}，联合完整事件准确率 {float(t['event_accuracy']):.2%}，状态准确率 {float(t['status_accuracy']):.2%}，峰值 {int(t['peak_bytes'])/2**20:.2f} MiB allocated。")
body += ["","FLOPs 采用主矩阵乘估算。每个 8 样本前向 3×8×(20×149×96²+4×149²×96) ≈0.864 GFLOPs。训练 32 样本前向+反向约 3 倍该前向的线性缩放，正式 6,000 次约 62.2 TFLOPs/臂。估算不含小头、归一化、内存搬运和验证。两组 H20 相同型号且按启动记录空闲，单独节点速度波动不作算法加速证据。","",
        f"整个 P183/P184 实际 H20 持卡 {sum(r['hold_seconds'] for r in receipts):.2f} 秒、{sum(r['GPU_hours'] for r in receipts):.5f} GPU·h，含第一次反序列化失败。无第二 Seed、双属性或 DFT 作业。"]
(P/"P183_Compute_Cost.md").write_text("\n".join(body)+"\n")
