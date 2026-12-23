"""Produce baseline, paired comparisons, resource accounting and release review."""
from report290 import *
from hashlib import sha256
from random import Random

def digest(path):
    h = sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()

historical = read(A/"P268_Historical_Evidence.csv")
history_perf = next(ROOT.parent.glob("P108_*/reports/P108_B2_performance_baseline.md"))
evidence = [
    ("P268_System_Architecture.md", "冻结运行链", """
MatterGPT P195 双属性条件输入进入 Transformer，然后由主 LM head 产生 183 个 logits；窗口 415。C2 接受当前请求和剩余步数，按合法支持选 Token，累积 SLICES 文本。原生终止验证 → P96 CIF 重建与几何检查 → P0/ALIGNN 代理 → E3 匹配 → D4 质量筛选和 MaxMin。D4 接受候选池，生成分布归因于其上游。

B0 是原始 MatterGPT，B1 是 MatterGPT+C2，B2 在本轮算法协议中记录为 C2+D4。历史 P107/P108 的 B0/B1/B2/B3 是调度器臂；其 B2 指连续活跃行调度。两套命名分别引用。
"""),
    ("P268_C2_State_Definition.md", "状态与约束", """
固定顺序为 header、atoms、second、image、edge（不同历史实现对 pending 首端点用不同变量名）。记录元素段长度 n、已触达节点 covered、待完成 u/v、边身份集合、已看到项和剩余 415 窗口预算。合法支持按未覆盖节点闭合下界和当前相位计算。返回两个端点和一个图像位构成周期边事件。EOS 许可单独检查状态是否在可闭合边界及覆盖，原生 SLICES 校验还检查完整图。ASCII token 解释、语义局限与实际实现通过冻结代码锁，不假设 C2 推导几何可实现性。

""" + mdtable(status,[("cohort","来源"),("phase","相位"),("steps","位置数"),("le_16","≤16 候选"),("eos","EOS 可选")]) + "\n"),
    ("P268_GPU_CPU_Execution_Profile.md", "冻结运行链分项计时", f"""
历史计量（240 请求 × 3 次）中 B0 静态与 B2 连续批的生成耗时中位为 25.705 和 20.739 s；计入公共 P96 和查重后，合理唯一吞吐 89.846→93.316 CIF/min（+3.86%）。历史 B3 更慢。GPU 同步与单 kernel 时序没有可独立拆分的双臂数据。{link(history_perf,start=A)}。

本次 CPU 固定前缀重放 12 个目标、830 次模型 batch forward、2,260 个有效行位置。模型 {profile['component_ns']['model_ns']/1e9:.6f} s；约束 mask {profile['component_ns']['mask_ns']/1e9:.6f} s；应用 mask + softmax {profile['component_ns']['mask_apply_ns']/1e9:.6f} s；状态更新 {profile['component_ns']['transition_ns']/1e9:.6f} s。含首轮框架开销，原始计时逐位置保存。GPU KV/活跃行性能由历史账本给出。本轮运行不包含真实 GPU 前向、CUDA transfer、CUDA sync 或新 GPU 端到端测量。[CPU 逐层记录](P268_CPU_Layer_Profile.csv)。

12 个已完成的四槽 D4 决策共 {profile['d4_ns']/1e6:.6f} ms。在线生成、重建、性质代理、去重不得与这一微基准直接相加。原 P96 整项、ALIGNN/P0 整项与 B1 增量在 [成本表](P268_Generation_Cost_Baseline.csv) 分列。
"""),
    ("P268_Data_Integrity.md", "历史身份和划分", f"""
- Development/Validation/Discovery 分别 P225、P252 和 P258 已归档 B1 请求各 96，共 288。原请求、重建状态、候选池仅凭 row_id 三方严格一致后纳入。每条都有权重、目标、种子、来源文件和支持；缺重建的请求仍纳入。历史端点共享不意味着各时期独立训练。
- 预留 P259 B1 共 96，仅 I18 进入 P289。确认脚本断言与开发和 Discovery 的目标 ID、条件互斥；按同历史模型的目标留出解释。P146 Final 未解封。
- 历史索引 {len(historical)} 行，{sum(bool(r['path']) for r in historical)} 项定位文件与 SHA。空路径保留。P211–P215 未定位独立执行件，仅引用后续历史说明。[历史证据索引](P268_Historical_Evidence.csv) · [签名数据](../manifests/historical_asset_lock.json) · [冻结合同](../manifests/prereg.md)。
"""),
    ("P268_Resource_Availability.md", "资源可用性", """
2026-12-07 北京时间检查了 compute-1 与 compute-2，三个时点均无可独占 H20。09:55 时 compute-2 GPU0 占用 668 MiB 且有两个进程。10:08 最后复核占用 29,106 MiB，仍不可独占。保留设备 UUID 与查询结果。只读取设备状态，无 GPU 进程由本实验启动。CPU 实验与离线 sm_90 编译完成。实机 GPU 项 I07–I12 保留 BUDGET_LIMITED。
[compute-1 早次](../logs/compute-1_recheck.txt) · [compute-2 早次](../logs/compute-2_recheck.txt) · [compute-1 最后复核](../logs/compute-1_final_check.txt) · [compute-2 最后复核](../logs/compute-2_final_check.txt) · [编译日志](../logs/cuda_wire_compile.log)。
"""),
]
for file, title, body in evidence:
    put(A/file,f"# {title}\n\n{body}")
put(F/"P290_System_Baseline.md", f"""
# 冻结系统基线

本轮对 288 条真实历史请求和 41,385 个 C2 状态记录了身份、相位和合法支持。历史 B2 连续批在同请求生成段的中位耗时 25.705→20.739 秒（−19.3%），纳入重建和去重后的合理唯一 CIF 吞吐 89.846→93.316/min（+3.86%）。三次测试共用同一历史请求集。这是后续端到端系统方法必须比较的运行点。{link(history_perf)}。

CPU 固定前缀计时可复核前向、mask、softmax 和状态更新。I04 的 CPU 新生成、P96、P0 和 ALIGNN 计时独立列出。各轮模型权重相同，新 GPU 计时为空。
""" + "\n\n" + "\n".join(f"- {link(A/file, title)}" for file,title,_ in evidence) +
    "\n\n" + mdtable(cost,[("scope","分组"),("requests","B1 请求"),("gen_b1_s","历史 B1 生成 s"),("p96_b1_incremental_s","历史 B1 P96 增量 s"),("property_time_scope","代理计时归属")]))

def paired_ci(values):
    rng = Random(268290)
    n = len(values)
    means = sorted(mean(rng.choices(values, k=n)) for _ in range(20000))
    q = quantiles(means, n=1000,method="inclusive")
    return mean(values), q[24], q[974]

def pairrow(id, scope, comparison, metric, values):
    d, lo, hi = paired_ci(values)
    return dict(stage=id,scope=scope,cmp=comparison,metric=metric,diff=d,lo=lo,hi=hi,
                n_units=len(values),gate=False)

target_r13=defaultdict(list)
for row in r13:
    y=float(row["observed_cpu_ms"])
    target_r13[row["target"]].append(abs(float(row["median_baseline_ms"])-y)-abs(float(row["predict_ms"])-y))
r14targets=defaultdict(dict)
for row in pilot(14,"per_target.csv"):
    r14targets[row["target"]].setdefault(row["method"],[]).append(float(row["ns"]))
pa13=pairrow("I13","Discovery CPU, positive=MAE reduction","median-predictor","absolute_error_ms",
             [mean(ds) for ds in target_r13.values()])
pa14=pairrow("I14","Discovery CPU, descriptive target-block mean","native-projected",
             "relative_mask_time_reduction",
             [1-mean(t["projected"])/mean(t["native"]) for t in r14targets.values()])
by_case = {p["target_id"]: {} for p in pools}
for pool in pools:
    by_case[pool["target_id"]][pool["policy"]] = int(pool["rows"][0]["valid"])
raw_pairs4 = [pairrow("I04","4 native-EOS failures, unmatched cost, descriptive",f"witness-{b}",
                      "reasonable_cif_absolute_rate",
                      [a["witness"]-a[b] for a in by_case.values()]) for b in ("random_edit","full_resample")]
write(F/"P290_Paired_Effects.csv", pairs + [pa13, pa14] + raw_pairs4)
write(D/"P289_Paired_Effects.csv", [r for r in pairs if r["stage"] == "I18"])
public = {
    "I01–I03": ("[P-GCD](https://starai.cs.ucla.edu/papers/DangICML26.pdf) · "
                "[ASAp](https://arxiv.org/abs/2405.21047) · [TreeCoder](https://doi.org/10.1145/3808347)",
                "条件于全局合法语言的分布、可达补全/重要性校正已有。这里的周期约束 oracle 只覆盖两步或小域，未显示新概率机制。"),
    "I04–I06": ("[Approximately Aligned Decoding 作者实现](https://github.com/amazon-science/Approximately-Aligned-Decoding) · "
                "[DCCD](https://proceedings.mlr.press/v306/reddy26a.html) · [TreeCoder](https://doi.org/10.1145/3808347)",
                "已有回退、草稿约束、树搜索。P166 N18 本地另有尾部修复；本轮只测 witness 单编辑增量。"),
    "I07–I09": ("[Neural Vocabulary Selection](https://arxiv.org/abs/1610.00072) · "
                "[Gram2Token](https://proceedings.mlr.press/v306/hua26b.html) · [CFGzip](https://arxiv.org/abs/2605.29986) · "
                "[XGrammar 源码文档](https://github.com/mlc-ai/xgrammar/blob/main/docs/start/constrained_decoding.md)",
                "词表剪裁、GPU 约束更新和 mask 压缩有前驱。尚无周期状态专用布局在 H20 的独立收益。"),
    "I10–I12": ("[XGrammar](https://catalyst.cs.cmu.edu/projects/xgrammar.html) · "
                "[Orca](https://www.usenix.org/conference/osdi22/presentation/yu) · "
                "[PagedAttention](https://arxiv.org/abs/2309.06180) · [Sarathi](https://arxiv.org/abs/2403.02310)",
                "异步 grammar、迭代批处理和分块调度已有。历史 B2/B3 是可直接核查的强本地对照，相关机制不重复申报。"),
    "I13–I16": ("[Learning-to-rank for LLM scheduling](https://proceedings.neurips.cc/paper_files/paper/2024/file/6c8985579293e0209bdaa4f21bb1d237-Paper-Conference.pdf) · "
                "[FastServe](https://arxiv.org/abs/2305.05920) · [SGLang](https://arxiv.org/abs/2312.07104) · "
                "[XGrammar2](https://arxiv.org/abs/2601.04426) · [Test-time compute allocation](https://arxiv.org/abs/2408.03314)",
                "成本预测、缓存复用、预算配置已有近邻。I14 投影约束状态，与 P173 F03/F04 邻近；I16 需要稳定超过普通 UCB。"),
    "I17–I20": ("[Machine-checked constrained decoding](https://arxiv.org/abs/2611.38514) · "
                "[Lean 源码](https://github.com/ucsd-formal/constrained-decoding-formalization) · "
                "[NEZHA](https://www.cs.columbia.edu/~suman/docs/nezha.pdf) · [Pythia](https://arxiv.org/abs/2005.11498) · "
                "[Nautilus](https://www.ndss-symposium.org/ndss-paper/nautilus-fishing-for-deep-bugs-with-grammars/) · "
                "[Conformal Risk Control](https://arxiv.org/abs/2208.02814)",
                "形式化受限解码、差分模糊测试、语法模糊测试和风险门禁均有前驱。真实状态覆盖、故障注入、理论定理及端到端系统改善分开。"),
}
put(F/"P290_Literature_Novelty_Audit.md", f"""
# 文献与机制去重

访问日期 2026-12-07（北京时间）。链接用于核对公开方法或作者实现。已测强基线限定为总表标明的本地实现；外部仓库的端到端移植未执行。没有从相关论文引入跨任务效果量。

""" + "\n\n".join(f"## {g}\n\n{notes}\n\n{refs}。" for g,(refs,notes) in public.items()) +
    f"\n\n## 本地历史\n\n同一方法的学术去重需结合代码、逐目标结果和决策。{link(A/'P268_Historical_Evidence.csv')} 包含 P166、P173、P159、P225、P260 等真实路径与 SHA。")

resources = []
for f in sorted((ROOT/"logs").glob("*.resources.txt")):
    s = f.read_text()
    def value(label):
        return re.search(re.escape(label)+r": (.+)",s).group(1).strip()
    time = value("Elapsed (wall clock) time (h:mm:ss or m:ss)")
    nanos = sum(float(a) * 60**i for i, a in enumerate(reversed(time.split(":"))))
    resources.append(dict(stage=f.name.replace(".resources.txt",""), wall_s=round(nanos, 2),
                  cpu_user_s=value("User time (seconds)"), cpu_system_s=value("System time (seconds)"),
                  peak_rss_MiB=f"{float(value('Maximum resident set size (kbytes)'))/1024:.1f}",
                  exit=value("Exit status"), gpu_h=0, evidence=link(f)))
put(F/"P290_Compute_Cost_Summary.md", f"""
# 实际计算与资源

批准的上限 24 GPU·h，本轮消耗 0，训练次数为 0。两台 H20 都未找到独占卡。资源快照为只读查询。CPU 作业的累计墙钟分段求和 {sum(r['wall_s'] for r in resources):.2f} s；该数包含重叠和失败尝试，整轮实际历时另计。峰值为各进程报告值，工作集实际共享量未测。CPU 与 GPU 成本不得相互替代。

I04 新 CPU 生成 544 次前向、12 条请求；11 次 P96、4 个工作进程，单项墙钟 27.80 秒含 16.03 秒热身。9 份 CIF 单独做 P0（14.32 秒）和 ALIGNN（65.39 秒）。初次重建管线因缺 task 字段停止；只补同一批输入的元数据后修复并留痕，未重复生成。输出完整列表和替代实验限于冻结模型和 CPU。
{link(STAGES[272]/'repair_attempts.csv')} · {link(ROOT/'logs/geometry_repair.log')}。

""" + "\n\n" + mdtable(resources,[("stage","阶段"),("wall_s","墙钟 s"),("cpu_user_s","CPU 用户 s"),
    ("cpu_system_s","CPU 系统 s"),("peak_rss_MiB","峰值 RSS MiB"),("exit","退出码"),("gpu_h","GPU·h"),("evidence","记录")]))
