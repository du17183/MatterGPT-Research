"""Build the research reports from completed pilots and frozen archival evidence."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median, quantiles
import csv
import json
import re

ROOT = Path(__file__).resolve().parents[1]
A, D, F = [next(ROOT.glob(prefix + "*")) for prefix in ("P268_", "P289_", "P290_")]
STAGES = {i: next(ROOT.glob(f"P{i}_*")) for i in range(269, 289)}

def read(path, delimiter=","):
    with path.open() as file:
        return list(csv.DictReader(file, delimiter=delimiter))

def jread(path):
    return json.loads(path.read_text())

def put(path, content):
    path.write_text(content.strip() + "\n")

def write(path, rows):
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def link(path, label=None, start=F):
    import os
    return f"[{label or path.name}]({os.path.relpath(path, start)})"

def mdtable(rows, fields):
    return "\n".join([
        "| " + " | ".join(label for _, label in fields) + " |",
        "| " + " | ".join("---" for _ in fields) + " |",
        *["| " + " | ".join(str(row.get(key, "")).replace("|", "∣").replace("\n", " ")
                            for key, _ in fields) + " |" for row in rows]
    ])

def pilot(i, name="pilot.csv"):
    return read(STAGES[268 + i] / name)

def avg(rows, key):
    return mean(float(row[key]) for row in rows if row[key] != "")

def ratio(rows, key):
    return sum(row[key] == "True" for row in rows) / len(rows)

def msec(rows, key):
    return median(float(row[key]) for row in rows) / 1e6

pairs = read(D / "paired_mechanisms.csv") + read(D / "I18_strong_template_effects.csv")
pool_file = STAGES[272] / "endpoint_repair_retry/discovery/pools.json"
pools = jread(pool_file)
arms = defaultdict(Counter)
for pool in pools:
    for row in pool["rows"]:
        arm = arms[pool["policy"]]
        arm["requests"] += 1
        arm["reasonable"] += bool(row["valid"])
        arm["joint"] += bool(row["valid"] and row["joint"])

repair = "; ".join(f"{item} {arms[item]['reasonable']}/4 合理、{arms[item]['joint']}/4 联合代理命中"
                   for item in ("witness", "random_edit", "full_resample"))
tail = pilot(2)
status = read(A / "P268_C2_State_Statistics.csv")
profile = jread(A / "P268_profile_receipt.json")
registry = read(ROOT / "manifests/directions.tsv", "\t")
cost = read(A / "P268_Generation_Cost_Baseline.csv")
host_mask = pilot(8, "host_shadow.csv")
mask = pilot(9)
sparse = pilot(7)
overlap = pilot(10)
r14 = pilot(14)
median14 = {arm: {v: msec([r for r in r14 if r["method"] == arm], v) for v in ("mask_ns", "total_ns")}
            for arm in ("native", "projected")}
pct14 = 100 * (1 - median14["projected"]["mask_ns"]/median14["native"]["mask_ns"])
r13 = [r for r in pilot(13) if r["cohort"] == "disc"]
mae13, base13 = [mean(abs(float(r[k])-float(r["observed_cpu_ms"])) for r in r13)
                 for k in ("predict_ms", "median_baseline_ms")]
r19 = pilot(19)
r20 = next(r for r in pilot(20) if r["cohort"] == "disc" and r["method"] == "cheap_geometry_proxy")
r15 = pilot(15)
mode15 = sorted({r["mode"] for r in r15})
p95 = lambda xs: quantiles(xs, n=100, method="inclusive")[94]
def r15p(mode):
    return p95([float(r["completion"])-float(r["offered"]) for r in r15 if r["mode"] == mode])
r15desc = "、".join(f"{m} {r15p(m):.3f}" for m in mode15)

items = [
("INCONCLUSIVE", "48 条真实正例前缀、8 个负边界、7 个小域 oracle。有限尾状态结论与 BFS 一致。", "无新增端点。仅有有限尾求解，未证全窗搜索成本或正向产出。", "未报告", "generation_pilots.py; strong_checks.py"),
("STOP", f"12 个真实两步尾；局部 C2 与 MC8 对精确有限尾的平均 TV 分别 {avg(tail,'local_tv'):.4f}、{avg(tail,'mc_tv'):.4f}。", "固定 MC8 增量劣于局部 C2。更长尾的通用方法仍需新假设。", "未报告", "generation_pilots.py"),
("INCONCLUSIVE", f"两步普通重要采样 64 粒子 TV {avg(tail,'smc_tv'):.4f}，ESS {avg(tail,'smc_ess'):.2f}/64。", "有概率诊断，机制接近已有 SMC。缺等预算的新生成质量。", "未报告", "generation_pilots.py"),
("STOP", repair + "。真实冻结 CPU 前向共 544 次。", "末尾单编辑先导未压过完整重抽，三臂成本不同，强对照增量未建立。", "四目标先导；未作确认性 CI", "native_repair.py; repair_eval_retry.py"),
("INCONCLUSIVE", "12 条真实图事件重排检查。保留多重边和周期自镜像语义，留出草稿模型训练和真实对照。", "真实重排证据限接口。未验证草稿接受率、端到端收益。", "未报告", "generation_pilots.py"),
("STOP", f"固定真实尾可行质量：贪心 {avg(tail,'static_greedy'):.4f}，top-p {avg(tail,'static_top_p'):.4f}，熵策略 {avg(tail,'dynamic_prob'):.4f}。", "预设熵规则未超过普通 top-p。无证据扩到正式 Cohort。", "未报告", "generation_pilots.py"),
("BUDGET_LIMITED", f"{len(sparse)} 个 CPU 样本轮；dense {msec(sparse,'dense_ns')*1000:.2f} μs，合法行 gather {msec(sparse,'ragged_ns')*1000:.2f} μs，logit 最大差 {max(float(r['max_abs']) for r in sparse):.2e}。", "H20 稀疏基准、普通 GPU gather、端到端计时不可用。183 词小输出下预期贡献有限。", "CPU 微基准描述；H20 未测", "infra_pilots.py; c2_kernels.cu"),
("BUDGET_LIMITED", f"{len(host_mask)} 真状态 host 编码检查全通过；共享 CPU/CUDA 转移离线编译了 sm_90。", "H20 状态一致性、吞吐、同步开销未测。原生终止仍外部。", "未报告", "infra_pilots.py; c2_wire.hpp; c2_kernels.cu; host_probe.cpp"),
("BUDGET_LIMITED", f"{len(mask)} 个 mask 逐位可恢复；183 B byte mask→24 B bitset；image 相位类别码 1 B。", "压缩率已测，传输和解包延迟无实机证据。", "固定编码长度，不需区间", "infra_pilots.py; c2_kernels.cu"),
("BUDGET_LIMITED", f"{len(overlap)} 个真实位置；排序前四合法候选覆盖实际选择 {ratio(overlap,'hit')*100:.2f}%。", "CPU 状态重放；未记录真实 logits top-k 或 CUDA 重叠时间。", "未报告", "infra_pilots.py"),
("BUDGET_LIMITED", "CPU 相位计时已记录。GPU launch、传输、同步和交叉点均待测，冻结默认全 CPU。", "只读 GPU 检查未发现可独占卡。", "未报告", "infra_pilots.py"),
("BUDGET_LIMITED", f"重放 {len(pilot(12,'historical_batch_replay.csv'))} 条旧真实计时；历史 B3 比 B2 约慢 5–6%。", "新调度未独立 GPU 运行；历史 B3 负例保留。", "新对照未测", "infra_pilots.py"),
("INCONCLUSIVE", f"{len(r13)} 条 Discovery 请求；CPU 成本预测 MAE {base13:.6f}→{mae13:.6f} ms。", "已观测前缀可预测 CPU 成本；真实队列的 P95、吞吐、显存和等预算对照缺失。", "预测误差按目标配对区间见总表", "infra_pilots.py"),
("INCONCLUSIVE", f"同轨迹同容量配对；CPU 约束中位 {median14['native']['mask_ns']:.3f}→{median14['projected']['mask_ns']:.3f} ms，下降 {pct14:.2f}%。", "未达到 CPU 30% 放行线；全阶段收益未测，既有状态规约工作高度重叠。", "目标级 CPU 配对另列", "infra_pilots.py"),
("STOP", f"92 条 CPU 服务记录及模拟到达，延迟 P95（ms）：{r15desc}。", "预声明准入机制未赢 FIFO 槽。显存为代理，未对生产排队作结论。", "未报告", "infra_pilots.py"),
("INCONCLUSIVE", "每臂固定 6000 token；预算反馈相对配额 +4.25 pp，相对普通 UCB +0.52 pp。", "UCB 基线差值不足，区间跨零，未开留出。记录了 P96 成本，资源并未完全匹配。", "配额 [−1.22, 11.89] pp；UCB [−0.87, 2.34] pp", "confirm.py; infra_pilots.py"),
("STOP", "41,385 真实前缀与 87 小域状态差分无不一致。", "检查覆盖可作为验证附录。未提供端到端证明或额外发现。", "描述性覆盖；状态有相关性", "reliability_pilots.py"),
("STOP", "留出首 16 次较随机多发现 1.25 类注入故障；较交叉模板为 0.00。", "强固定模板能复现优势；192 次覆盖及真实生产故障未超过强基线。", "随机 [0.50, 2.125]；交叉模板 [−0.375, 0.375] 类", "reliability_pilots.py; confirm.py; strong_checks.py"),
("STOP", f"{len(r19)} 份 47 B 证书，2,427 次注入均拒绝；生成 {msec(r19,'generate_ns')*1000:.2f}、验证 {msec(r19,'verify_ns')*1000:.2f}、完整解析 {msec(r19,'full_parse_ns')*1000:.2f} μs（各自中位）。", "完整集合见证与前缀绑定可行，验证本身已慢于完整解析。", "耗时描述；未报告 CI", "reliability_pilots.py"),
("DATA_BLOCKED", f"Discovery 便宜规则拒绝 {r20['rejected']} 个候选；{r20['qualified_dropped']} 个本可合格。12 目标下即使 0 次假拒，单侧上限仍为 {100*(1-.05**(1/12)):.2f}%。", "安全门为 10%；现有校准目标不足，观察到的代价也阻止提前拒绝。", "单侧精确上界；表含实测情况", "reliability_pilots.py"),
]

def output_pilot(i):
    stage = STAGES[268+i]
    return (stage / "host_shadow.csv" if i == 8 else
            stage / "historical_batch_replay.csv" if i == 12 else stage / "pilot.csv")

rows = []
for i, entry in enumerate(registry, 1):
    verdict, effect, limit, ci, code = items[i-1]
    group = "生成" if i <= 6 else "GPU/Runtime" if i <= 16 else "可靠性"
    row = dict(entry, group=group, effect=effect, ci95=ci, compute="本轮 GPU·h 0；CPU 阶段见成本表",
               novelty=entry["local_overlap"] + "；尚未达到独立贡献门槛",
               decision=verdict, limit=limit, evidence=str(output_pilot(i).relative_to(ROOT)), code=code)
    rows.append(row)
    stage = STAGES[268+i]
    code_links = " · ".join(link(ROOT / "src" / f, start=stage) for f in code.split("; "))
    supporting = [p for p in sorted(stage.glob("*")) if p.is_file() and p.name != "README.md"]
    evidence_links = " · ".join(link(p, start=stage) for p in supporting)
    repair_link = ""
    if i == 4:
        repair_link = "\n\n12 次真实请求、CIF、失败和代理见 [重试归档](endpoint_repair_retry/discovery/)；初次缺 task 字段，原失败保留在 [初次归档](endpoint_repair/discovery/)。"
    if i == 18:
        repair_link = "\n\n[P289 留出和最强对照](../P289_strong_baseline_confirmation/P289_GO_STOP_Decision.md)。"
    put(stage/"README.md", f"""
# {row['id']} {row['name']}

**{verdict}**。{limit}

- 机制。{row['mechanism']}
- 对照。{row['fair_baseline']}
- 结果。{effect}
- 不确定度。{ci}
- 历史重叠。{row['local_overlap']}
- 文献。{row['prior']}。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。{code_links}。
- 原始结果。{evidence_links}。{repair_link}

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
""")
write(F/"P290_20_Directions_Comparison.csv", rows)
for group, name in [("生成", "Generation"), ("GPU/Runtime", "GPU_Runtime"), ("可靠性", "Reliability")]:
    write(F/f"P290_{name}_Results.csv", [r for r in rows if r["group"] == group])
display = [dict(r, name=f"[{r['name']}]({link(output_pilot(i), start=F).split('](')[1][:-1]})") for i,r in enumerate(rows,1)]
put(F/"P290_20_Directions_Results.md", """
# 20 项结果

C2 为冻结的生成机制，D4 为系统选择模块。这里的 I18 指边界差分测试，历史 P256–P260 的 I18 指 Best-of-K 教师训练。

生成臂使用相同冻结模型或已锁定历史池。I04 实际尝试了新端点，其他方向的短尾和重放结果按实际单位报告。I07–I12 完成 CPU 重放或离线编译，正式 GPU 对照 BUDGET_LIMITED。STOP 限于所测机制或预注册路线。
""" + "\n\n" + mdtable(display, [
    ("id","编号"), ("name","方法与结果"), ("effect","观察"), ("ci95","不确定度"), ("decision","裁决"), ("limit","证据边界")]))
put(F/"P290_Algorithm_Definitions.md", """
# 机制及对照

同一前缀状态只有一个冻结 C2 合法支持。概率估计以冻结 logits 为底，I01 的短尾可达性使用有限剩余预算；I02 的完成概率以 h(s)=Σₐp(a|s)h(s+a) 定义；I03 以局部 C2 作提议，对终局条件分布使用必要性比率并报告 ESS。I06 仅按当前支持上的熵在固定策略间切换。C2 的原生终止检查保持冻结。

I07 的合法行投影为 W[A]h；softmax 分母覆盖同一集合 A。I09 打包逐 Token 位，image 相位使用构造上可逆的类别码。I16 对未完成最后一次动作截断计费，不给该动作终端收益。I17 校验独立解析下的合法集合；I19 将完整允许集和前缀绑定后校验证书；I20 以目标级假拒绝的单侧精确上界控制提前拒绝。
""" + "\n\n" + mdtable(registry,[("id","编号"),("mechanism","最小机制"),("fair_baseline","强对照"),("local_overlap","本地前驱")]))
print("Direction outputs saved", dict(Counter(r["decision"] for r in rows)))
