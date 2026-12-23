"""Render TeX tables from the verified evidence extracts."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"evidence/data"
TABLES = ROOT/"manuscript/tables"


def load(name):
    with (DATA/name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def tex(name, alignment, titles, rows):
    out = [r"\small", rf"\begin{{tabularx}}{{\linewidth}}{{@{{}}{alignment}@{{}}}}", r"\toprule",
           " & ".join(titles)+r" \\", r"\midrule"]
    out.extend(" & ".join(map(str, row))+r" \\" for row in rows)
    out += [r"\bottomrule", r"\end{tabularx}"]
    (TABLES/f"{name}.tex").write_text("\n".join(out)+"\n")


def pct(value):
    return f"{100*float(value):.2f}"+r"\%"


def pp(value):
    return f"{100*float(value):+.2f}".replace("-","−")


def interval(low, high, scale=1, digits=2):
    return f"[{scale*float(low):.{digits}f}, {scale*float(high):.{digits}f}]".replace("-","−")


tex("c2_ablation","Xrrrr",["策略与参考","合理数变化","差值/百分点","配对 95\% CI","目标臂 GPU/s"],
    [(r["arm"]+"−"+r["baseline"],r["valid_baseline"]+"→"+r["valid"],f'{float(r["pp"]):+.1f}',
      interval(r["lo"],r["hi"],digits=1),f'{float(r["wall_gpu_s"]):.2f}') for r in load("c2_ablation.csv")])
tex("c2_external","Xrrrrr",["目标层","目标数","C0","C2","差值/百分点","配对 95\% CI"],
    [(name,r["targets"],pct(r["c0"]),pct(r["c2"]),pp(r["delta"]),interval(r["lo"],r["hi"],100))
     for name,r in zip(("全部目标","A：已见组成新条件","B：审计内未见组成"),load("c2_external.csv"),strict=True)])

rows = []
names = {"serial":"D01 串行","numpy":"普通 NumPy","unordered":"反序归约","original":"B3",
         "ordered":"保序复写","m512":"512 KiB 选配"}
for row in load("b3_comparison.csv"):
    if row["method"] not in ("serial","numpy","unordered","original"):
        continue
    rows.append((row["protocol"].capitalize(),names[row["method"]],
                 f"{row['objective']}/51",f"{row['gradient']}/51",f"{row['trace']}/51",f"{row['cif']}/51",
                 pct(row["relative"]) if row["relative"] else "基准",
                 interval(row["lo"],row["hi"],100) if row["lo"] else "—"))
tex("b3_comparison","lXrrrrrr",["协议","方法","目标","梯度","轨迹","CIF 字节","降时","95\% CI /\%"],rows)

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

tex("system_four","lllrrrrr",["臂","解码","重建","合理/768","唯一/288","联合/288","P96/s","重放/min"],[
    (r["arm"],r["decoder"],"D01" if r["backend"]=="native_serial" else "B3",r["valid"],r["d4_unique"],
     r["d4_joint"],format(float(r["p96_service_s"]),".1f"),format(float(r["per_min"]),".2f")) for r in load("system_four_arms.csv")])
replays = {(r["arm"],float(r["budget_s"])):r["reasonable_unique"] for r in load("system_replay.csv")}
effect = {float(r["budget_s"]):r for r in load("system_paired_effects.csv")
          if r["metric"]=="fixed_budget_unique" and r["contrast"]=="A3-A0"}
tex("system_budget","rrrrrX",["预算/s","A0","A1","A2","A3","A3−A0 与目标配对 95\% CI"],[
    (int(b),*(replays[a,b] for a in ("A0","A1","A2","A3")),
     str(int(float(effect[b]["effect"]))).replace("-","−")+" "+interval(effect[b]["lo"],effect[b]["hi"],digits=0))
    for b in sorted(effect)])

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
