"""Generate the I01 tables from sealed per-arm results and costs."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/"data/train_001"

def read(p):
    return json.loads(p.read_text())

def write(n,s):
    (ROOT/n).write_text(s.strip()+"\n")

def table(head, body):
    return "\n".join(["| "+" | ".join(head)+" |","| "+" | ".join(["---"]*len(head))+" |",
         *["| "+" | ".join(str(x) for x in r)+" |" for r in body]])

def num(x, n=5):
    return "—" if x is None else f"{x:.{n}f}"

def count(x, k):
    return f"{x[k]}/{x['n']}"

def main():
    d=read(RUN/"result.json")
    runtime=read(RUN/"runtime.json")
    adm=read(ROOT/"data/admission_summary.json")
    view=read(RUN/"view_held_out.json")
    rows=[]
    for k,r in d["controls"].items():
        rows.append((k,r["n"],num(r["fractional_rms"]),num(r["cell_metric"]),count(r,"match"),
             num(r["matcher_rms_normalized"]),count(r,"geometry_legal"),count(r,"exact_graph"),
             count(r,"cif_parse"),num(r["min_distance_avg_A"],3)))
    marks=[(r["arm"],"重包 + 整数剪切" if r["nonorthogonal_stress"] else "置换 + 原点",
          f"{r['means']['frac_view_RMS']:.4g}",f"{r['means']['SPD_view_error']:.4g}") for r in view]
    old=d["archived_physics"]
    write("Pilot_Results.md",f"""
# I01 Pilot 结果

**{d['status']}。** 固定种子 12201。500 个请求，495 个认证配对，训练 314、校准 76、持出 105。持出 104 个互斥组成组。5 个排除请求理由保留。队列是历史 AMFR 的 MP-20 相关试验，入组与注册偏向可恢复的图。结构持出与带标签商图持出采用共同组成规则，视图持出另测。

{table(['方法','分母','周期分数 RMS ↓','SPD ↓','双向结构匹配','匹配子集 RMSD','几何合法','E2 一致','CIF 可读','平均最短距 Å'],rows)}

各合法率以当臂全部测试请求为分母。P6 的 48 个历史源均能用 Stage 1 和 Stage 2 双 SHA 绑定，其中 8 个落在测试，单独报告。完整原生 Stage 3 的自由弛豫输出没有同图基坐标证书，分数误差和 SPD 留空；几何和拓扑按共同评估器重测。

## 持出等价视图

{table(['方案','变化','输出分数 RMS 漂移 ↓','输出 SPD 漂移 ↓'],marks)}

节点置换及全局原点平移满足本轮 FP32 对齐范围。一般基变换后的几何误差明显可见，协议把它当作压力测试，未对模型建立 GL(3,Z) 等变性。预测前没有读 Stage 2 或参考标签。

## 物理测量适用范围

原生完整臂的历史 NequIP 指标为合格 {old['qualified']}/{old['n']}、收敛 {old['converged']}/{old['n']}、旧匹配 {old['matched_legacy']}/{old['n']}，均值最大力 {num(old['mean_force'],4)} eV/Å，终态能量 {num(old['mean_energy'],4)} eV/atom。本轮的结构匹配重新用更严格统一合同，区别于旧匹配。神经臂的 MLIP 收敛、力、能量和 DFT 缺测。即便入口快也不能声称取代弛豫。

[逐样本指标](data/train_001/metrics.csv) · [预测几何](data/train_001/predictions.jsonl) · [持出视图](data/train_001/view_held_out.csv) · [机器裁决](data/train_001/result.json)。
""")
    effects=[]
    for k,r in d["comparisons"].items():
        if not r["pairs"]:continue
        ci=r["frac_95_CI"]; hc=r["cell_95_CI"]
        effects.append([k,r["pairs"],f"{r['frac_delta']:+.6f}",f"{100*r['frac_gain']:+.2f}%",
             f"[{ci[0]:+.6f}, {ci[1]:+.6f}]",f"{r['cell_delta']:+.5f}",f"[{hc[0]:+.5f}, {hc[1]:+.5f}]",
             f"{100*r['match_delta']:+.2f}",f"{100*r['legality_delta']:+.2f}"])
    write("Ablation_Results.md",f"""
# I01 等预算消融

误差差值定义为对照减 I01，正号表示 I01 更好。比率以对照均值为分母。匹配与合法变化为 I01 减对照，单位百分点。区间按组成重抽 4,000 次，条件于本轮训练种子。

{table(['对照','配对','分数差','相对收益','分数差 95% CI','SPD 差','SPD 差 95% CI','匹配差 pp','合法差 pp'],effects)}

同架构从直接输出切到残差表现显著更好；GNN 残差和关边残差均未被完整 I01 超越，无法把性能归给 Transformer 或显式周期边特征。对比直接臂的大效应主要体现确定性初值已包含大量几何。从 Stage 1 直接返回甚至比网络修正更接近真实参考。P6 只有 8 个严格持出配对，不能用该宽区间证明两方法等价。

[预注册](Experiment_Protocol.md) · [逐案及训练输出](data/train_001)。
""")
    cost=[]
    for k,r in runtime["arms"].items():
        cost.append([k,r["parameters"],r["selected_step"],num(r["train_s"],3),num(1000*r["model_s"],3),num(1000*r["batch_inference_s"],3)])
    write("Compute_Cost.md",f"""
# I01 资源与延迟

compute-1，既有 Python 3.10.12 / PyTorch。训练及模型调用单 CPU 线程，CUDA 不可见。注册与结构评估进程池上限 8，每 worker 单线程数值计算。训练数据各臂共享 420 更新、batch24、每臂 10,080 次样本曝光，均选中第 420 步。住留权重、种子和预测逐臂保存。

{table(['方法','参数','校准选档','训练秒','单结构模型中位 ms','105 结构模型批调用 ms'],cost)}

注册 {adm['wall_s']:.3f} 秒，训练与推理合计 {runtime['train_and_inference_wall_s']:.3f} 秒，统一结构评估 {d['evaluation_wall_s']:.3f} 秒。Python 冷启动与单独视图脚本用时未计入这三项。新过程总 GPU·h 为 0。

模型墙钟包含模型前向及 SPD 输出构造，排除数据特征提取、原生 Stage 1、重编码和弛豫。历史 Stage 1 / Stage 1+2 / 全流程平均每请求分别约 1.265 / 2.234 / 3.416 秒，在原记录边界读取；P6 解析优化持出子集仅有优化边界约 8.63 ms。这些测量边界和机器负载不同，不据此宣布端到端倍率。追加模型仍要先付 Stage 1 开销，且结构质量在本轮下降。

[实际计时](data/train_001/runtime.json) · [历史及共同几何](data/train_001/result.json)。
""")
    write("GO_STOP_Decision.md","""
# I01 最终裁决

**STOP，保留原生初始化、强对照和数据合同。** 数据身份、CPU 接口和 105 条持出预测完整。I01 相对同架构直接预测的坐标误差降低 77.90%，但相对等参数 GNN 残差变差 0.24%，坐标差的 95% CI 含零；显式周期边相对关边也未显示正向点改善。I01 相对原生 Stage 1 的分数坐标误差增加 11.29%，严格匹配 4/105 对 21/105。相对原生 Stage 2，I01 匹配 4/105 对 31/105。没有通过主要双对照和边消融门。

从零训练的直接臂用于定量区分残差与完整输出，未认证的 E1/E3 不纳入。单种子、固定 chart、同条件资料与物理缺测限制推广。现有数据能支持一套可信 CPU 比较基线。I01 不进入 GPU 或三 Seed，C2 不改动。

I02 暂不继续训练。节点和边的双向交互已有近源公开方法，转用显式边 Token 需要先写清能解决的独立周期问题。本轮没有该机制的消融证据，也没有否决所有节点–边方法。详见项目总裁决。

[Pilot](Pilot_Results.md) · [消融](Ablation_Results.md) · [资源](Compute_Cost.md)。
""")

if __name__=="__main__":
    main()
