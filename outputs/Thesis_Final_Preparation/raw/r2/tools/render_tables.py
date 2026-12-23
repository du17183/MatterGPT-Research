"""Render TeX tables from the verified evidence extracts."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"evidence/data"
TABLES = ROOT/"manuscript/tables"


def load(name):
    with (DATA/name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def tex(name, alignment, titles, rows, header_group=None):
    out = [r"\small", r"\setlength{\tabcolsep}{5pt}", r"\renewcommand{\arraystretch}{1.2}",
           rf"\begin{{tabularx}}{{\linewidth}}{{@{{}}{alignment}@{{}}}}", r"\toprule"]
    if header_group:
        out.append(header_group+r" \\")
    out.extend([" & ".join(titles)+r" \\", r"\midrule"])
    out.extend(" & ".join(map(str, row))+r" \\" for row in rows)
    out += [r"\bottomrule", r"\end{tabularx}"]
    (TABLES/f"{name}.tex").write_text("\n".join(out)+"\n")


def pct(value):
    return f"{100*float(value):.2f}"+r"\%"


def pp(value):
    return f"{100*float(value):+.2f}".replace("-","−")


def interval(low, high, scale=1, digits=2):
    return f"[{scale*float(low):.{digits}f}, {scale*float(high):.{digits}f}]".replace("-","−")


tex("c2_ablation",r"lXrr>{\raggedleft\arraybackslash}p{7.5em}",
    ["策略对照","合理 CIF 数", "差值/百分点", "配对 95\% CI", "目标臂 GPU 推理耗时/s"],
    [(r["arm"]+"−"+r["baseline"],r["valid_baseline"]+"→"+r["valid"],f'{float(r["pp"]):+.1f}',
      interval(r["lo"],r["hi"],digits=1),f'{float(r["wall_gpu_s"]):.2f}') for r in load("c2_ablation.csv")])
tex("c2_external","Xrrrrr",["目标层","目标数","C0","C2","差值/百分点","配对 95\% CI/百分点"],
    [(name,r["targets"],pct(r["c0"]),pct(r["c2"]),pp(r["delta"]),interval(r["lo"],r["hi"],100))
     for name,r in zip(("全部目标","A：已见组成新条件","B：审计内未见组成"),load("c2_external.csv"),strict=True)])

names = {"serial":"D01 串行","numpy":"普通 NumPy","unordered":"反序归约","original":"B3"}
comparison = [row for row in load("b3_comparison.csv") if row["method"] in names]
tex("b3_comparison","lXrrrr",
    ["协议","方法","目标逐位","梯度逐位","轨迹逐位","CIF 字节"],
    [(row["protocol"].capitalize(),names[row["method"]],
      *(f"{row[field]}/{row['stage2']}" for field in ("objective","gradient","trace","cif")))
     for row in comparison])
tex("b3_timing","lXrr",
    ["协议","方法","完整 P96 降时","配对 95\% CI/\%"],
    [(row["protocol"].capitalize(),names[row["method"]],
      pct(row["relative"]) if row["relative"] else "基准",
      interval(row["lo"],row["hi"],100) if row["lo"] else "—")
     for row in comparison])

rows=[]
for row in load("b3_budget.csv"):
    arm=row["arm"]
    if arm not in ("native_ordered","native_serial","hard_ordered","hard_serial"):
        continue
    rows.append(("原生" if arm.startswith("native") else "严格","串行" if "serial" in arm else "保序",
          "15\,000（延后检查）" if arm.startswith("native") else "15\,000（硬上限）",
          row["logical_fun_requests"],row["physical_scalar_evaluations"],row["batch_invocations"],
          row["rejected_complete_fg"]))
tex("b3_budget","llXrrrr",["协议","实现","限制值","逻辑请求","物理点","批","拒绝 FG"],rows)

system = load("system_four_arms.csv")
tex("system_four","llll" + r">{\centering\arraybackslash}X" * 2 + "r",
    ["臂","解码","重建","请求数","合理 CIF","合理唯一结构/288","联合代理命中/288"],
    [(r["arm"],r["decoder"],"D01" if r["backend"]=="native_serial" else "B3",r["requests"],
      r["valid"],r["d4_unique"],r["d4_joint"]) for r in system])
arm_service = {r["arm"]:float(r["p96_service_s"]) for r in system}
baselines = {"A2":"A0","A3":"A1"}
def timing_change(arm):
    if arm not in baselines:
        return "配对基线"
    base = baselines[arm]
    return pct(arm_service[arm]/arm_service[base]-1).replace("-", "−")+f"（对 {base}）"
tex("system_efficiency","lrrX",
    ["臂","P96 累计服务时间/s",r"\makecell{重放吞吐/\\合理唯一 CIF/min}","相对同解码基线的 P96 变化"],
    [(r["arm"],format(arm_service[r["arm"]],".1f"),format(float(r["per_min"]),".2f"),timing_change(r["arm"]))
     for r in system])
replays = {(r["arm"],float(r["budget_s"])):r["reasonable_unique"] for r in load("system_replay.csv")}
effect = {float(r["budget_s"]):r for r in load("system_paired_effects.csv")
          if r["metric"]=="fixed_budget_unique" and r["contrast"]=="A3-A0"}
tex("system_budget","l" + r">{\centering\arraybackslash}X" * 5 + "r",
    ["预算/s","A0","A1","A2","A3","A3−A0","95\% CI"],
    [(int(b),*(replays[a,b] for a in ("A0","A1","A2","A3")),
      str(int(float(effect[b]["effect"]))).replace("-","−"),
      interval(effect[b]["lo"],effect[b]["hi"],digits=0))
     for b in sorted(effect)],
    header_group=r" & \multicolumn{4}{c}{合理唯一 CIF 数} & \multicolumn{2}{c}{目标配对差}")
tex("system_environment","lX",["项目","冻结配置与证据范围"],[
    ("生成", "NVIDIA H20，历史生成记录；3 份 MLE 权重，FP32"),
    ("重建", "Intel Xeon Platinum 8457C，x86-64；单任务单线程，综合实验 10 个重建 worker"),
    ("内存", "正式主机总容量未核实；有分阶段服务与进程计量"),
    ("软件", "Python 3.10.12，PyTorch 2.9.0+cu128，NumPy 2.2.6，SciPy 1.15.3"),
    ("结构工具", "pymatgen 2025.6.14、ASE 3.29.0、SLICES v4.0.2，P96 按源码 SHA"),
    ("原生与模型", "GFN-FF 原生资产按哈希；NequIP 0.17.1 和 OAM 0.1 编译资产；ALIGNN 权重按身份锁，包版本待核实"),
])
tex("explorations","lXX",["方向","观察与阶段","最终定位"],[
    ("MTP/K2", "训练期多步监督探索，另列等预算基线", "历史对照。C2 使用冻结主预测头"),
    ("M01", "金标签保护未通过，后续训练未执行", "未确认实际生成效应"),
    ("S01", "最强暖态基线上的主要效果区间跨零", "没有开启独立负载验证"),
    ("B04、B16", "分别有局部精度和速度证据，全链判据未满足", "保留算术见证与工程结果"),
    ("候选恢复/早停", "较高离线节省上界，真实可执行策略未达质量门", "正式组合实验未开启"),
])
