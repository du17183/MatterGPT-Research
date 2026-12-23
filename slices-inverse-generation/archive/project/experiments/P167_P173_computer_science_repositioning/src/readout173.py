"""Final scientific readout of P167–P173 backed by pinned observations."""
from collections import Counter,defaultdict
from statistics import median
import numpy as np
from core173 import *

H=next(ROOT.glob("P167_*"))
C=next(ROOT.glob("P171_*"))
PILOT=next(ROOT.glob("P172_*"))
FINAL=next(ROOT.glob("P173_*"))

def link(p,name=None):
    return f"[{name or Path(p).name}]({p})"

def mk(p,title,content):
    md(p,f"# {title}\n\n{content}")

def mt(headers,rows):
    return "\n".join(["| "+" | ".join(headers)+" |","|"+"|".join("---" for _ in headers)+"|"]+
                      ["| "+" | ".join(str(v).replace("|","\\|") for v in r)+" |" for r in rows])

def repo(n,p="README.md"):
    return link(phase(n)/p)

def category_review():
    stages=[
        ("A 生成表示","P61–P67、P102–P105、P147–P159S","图事件、局部序列化、REVA 与 PEAR 无损编码","周期事件换名，普通 BPE 或批量边序增强","同计算有效性以 P159-S 终章为准"),
        ("B 生成合法性","P15–P16、P19、P30、P73","动态端点、覆盖、词法、闭合下界和 EOS","把 C2 已有的 Token mask 称为证书","原生图约束留给终态"),
        ("C 全局约束","PGCD P0–P5、P73–P75、N11–N13","周期维数、延续可达性、真死状态和回溯传播","普通秩门、DFS、nogood 或不连通一律拒绝","固定格式图之原生诊断仍可能优于 C2"),
        ("D 生成顺序","P62、P66、P67、P109–P110、N14","局部性与节点引用、等价边序的分布和端点","新名字包装邻接排序或 JS、一致性训练","边序改变预测不保证质量变动"),
        ("E 搜索与回溯","P39、P58、N01–N03、N08、P157、N12、N17–N18","边界再采样、预算、粒子、推测、图纠错","只增加采样次数或候选评估","等成本已否决多种局部改动"),
        ("F 概率分布","P63、P103–P105、N10、N13","有限等价似然、重排潜变量、路径/终点奖励","普通 EML、REVA、路径数倒数或 GFlowNet","真实全 E2 概率支持未认证"),
        ("G 候选集合","P69、P111–P119、P135–P140、N17","质量护栏下的 MaxMin 与多目标集合选择","D4/MaxMin/MMR/DPP 重新命名","强同池 Oracle 接近 D4"),
        ("H 数据效率","P24–P25、P26、P79–P82、N05–N06","规模与字段、选样、弱标签、主动学习","重跑简单选择、排序损失或标签预算","需要独立真实支持"),
        ("I Transformer 计算","P33、P45–P55、P57、P85–P104","MTP、带图引用的注意力、SSM、MoE 与投机","堆叠模块或缩短周期标数字符串","没有新的网络方向放行"),
        ("J CPU/GPU 推理","P107–P109、P159-S、N19–N20","B2 活跃行、SlotKV、安全回收、整线计时","普通批排序/缓存/增加 workers","跨阶段等待无对齐时钟"),
        ("K CIF 重建","P6–P8、P74–P75、P96、P120–P134、N19","图维数和族诊断、连续初值、矩阵与优化器","把符号证书当物理弛豫替换","几何是独立下游"),
        ("L 结构等价","P10、P120、P123–P124、N11","字面、周期电压图、几何三个层次","E2 端点匹配冒充生成状态或 E3","原生 C2 右语言有不同定义域"),
        ("M 物理评价","P11–P14、P65、P95、P146","独立代理、后端和小规模 DFT，质量与分母","把代理准确率当物理验证","本轮只消费已冻结评价"),
    ]
    return stages

def literature():
    studies=[
    ("F01","George C. Necula，Proof-Carrying Code，POPL 1997","https://doi.org/10.1145/263699.263712","生产者携带安全证明，消费者检查。ML 安全扩展案例；研究通用证书范式，项目绕行格是不同谓词。作者代码未核实。","https://homes.cs.washington.edu/~mernst/teaching/6.893/readings/necula-popl97.pdf"),
    ("F01","L. Zoubritzky、F.-X. Coudert，CrystalNets.jl: Identification of Crystal Topologies，SciPost Chemistry 2022","https://www.coudert.name/papers/10.21468_SciPostChem.1.2.005.pdf","周期图规范化、网络分类有成熟算法。F01 验证完整绕行子格的证据，而不主张全图规范化原创。","https://github.com/coudertlab/CrystalNets.jl"),
    ("F02","Clarke、Grumberg、Jha、Lu、Veith，Counterexample-Guided Abstraction Refinement，CAV 2000 / JACM 2003","https://www.cs.cmu.edu/~emc/papers/Papers%20In%20Refereed%20Journals/Counterexample-guided%20abstraction%20refinement.pdf","抽象执行反例需要判实后再精化，经典模型检查。F02 只把原生 terminal 谓词中的证人编成一个固定子句。历史作者工件未核实。","https://doi.org/10.1007/10722167_15"),
    ("F02","Régin、De Maria、Bonlarron，Combining Constraint Programming Reasoning with Large Language Model Predictions，CP 2024","https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.CP.2024.25","生成候选域加 CP 传播，在长度、词汇等文本约束上与 Beam 比较。没有核实论文专属代码。","https://arxiv.org/abs/2407.13490"),
    ("F03","Dana Angluin，Learning Regular Sets from Queries and Counterexamples，Information and Computation 1987","https://people.eecs.berkeley.edu/~dawnsong/teaching/s10/papers/angluin87.pdf","L*、右语言与等价反例。不把有限有界检查视作语言学习，作者代码未核实。","https://doi.org/10.1016/0890-5401(87)90052-6"),
    ("F03","Geng、Josifoski、Peyrard、West，Grammar-Constrained Decoding for Structured NLP Tasks without Finetuning，EMNLP 2023","https://arxiv.org/abs/2305.13971","输入依赖语法支持结构化输出，在信息抽取、实体消歧和句法解析上比较。F03 证明 SLICES 特定的有界右语言。","https://github.com/epfl-dlab/GCD"),
    ("F04","Dong 等，XGrammar，MLSys 2025","https://proceedings.mlsys.org/paper_files/paper/2025/hash/5c20ca4b0b20b0bd2f1d839dc605e70f-Abstract-Conference.html","区分依赖上下文的 Token，缓存预算，重叠 GPU 运行。NFA/PDA 功能与端点 bitset 的局部分块不同，预编译框架已是强先例。","https://github.com/mlc-ai/xgrammar"),
    ("F04","XGrammar 2，2026 预印本","https://arxiv.org/abs/2601.04426","面向动态结构输出的扩展和端到端引擎。从该论文的动态语法效率不可外推本项目。","https://github.com/mlc-ai/xgrammar"),
    ("T01","Topcuoglu、Hariri、Wu，Performance-Effective and Low-Complexity Task Scheduling for Heterogeneous Computing，IEEE TPDS 2002","https://disco.ethz.ch/courses/fs14/seminar/paper/Jochen/4.pdf","HEFT、CPOP 用向上秩与预计完成时间进行列表调度。在多类任务 DAG 比较。作者工件未核实。","https://doi.org/10.1109/71.993206"),
    ("T01","Zhong 等，DistServe，OSDI 2024","https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin","在 LLM serving 中分离 prefill 与 decode，优化满足 SLO 的 goodput。这里是 GPU 与 CPU 重建的跨阶段瓶颈。","https://github.com/LLMServe/DistServe"),
    ("T02","Hammer、Khoo、Hicks、Foster，Adapton，PLDI 2014","https://matthewhammer.org/adapton/","需求驱动依赖图和校验后复用是通用机制。没有用于绕开材料失败分母的权限。作者页链接实现。","https://matthewhammer.org/adapton/"),
    ("T02","Snell、Lee、Xu、Kumar，Scaling LLM Test-Time Compute Optimally，ICLR 2025","https://proceedings.iclr.cc/paper_files/paper/2025/hash/1b623663fd9b874366f3ce019fdfdd44-Abstract-Conference.html","按难度调整搜索与验证资源，在推理题任务研究 test-time compute。F02/T02 的确定性拒绝不能由难度排序替代。精确运行代码未核实。","https://arxiv.org/abs/2408.03314"),
    ("T03","Agrawal 等，Sarathi-Serve，OSDI 2024","https://www.usenix.org/conference/osdi24/presentation/agrawal","分块预填充与无停顿批次优化延迟吞吐。队列和资源调度应对照普通 SPT/LPT。","https://github.com/microsoft/sarathi-serve"),
    ("T03","Zhen Zheng 等，BatchLLM，预印本 2024，v3 2026","https://arxiv.org/abs/2412.03594","全局前缀共享和离线多请求批调度，说明普通分组不足以形成独立增量。论文专属实现未核实。","https://arxiv.org/abs/2412.03594"),
    ("S01","Chen、Han、Hu、Ruiz、Liu，Order Matters: Probabilistic Modeling of Node Sequence for Graph Generation，ICML 2021","https://proceedings.mlr.press/v139/chen21j.html","Node-order 自同构路径似然和变分提议，已提供结构级 MLE 的先例。周期 GL 图表、C2 及验证域另行定义。作者代码地址未认证。","https://arxiv.org/abs/2106.06189"),
    ("S01","Park、Wang、Berg-Kirkpatrick、Polikarpova、D’Antoni，Grammar-Aligned Decoding，NeurIPS 2024","https://proceedings.nips.cc/paper_files/paper/2024/hash/2bdc2267c3d7d01523e2e17ac0a754f3-Abstract-Conference.html","ASAp 用 expected futures 近似语言条件分布。在代码与结构化文本验证，明确逐步 Mask 与全局条件化差别。","https://arxiv.org/abs/2405.21047"),
    ("S02","Xiao 等，SLICES，Nature Communications 2023","https://www.nature.com/articles/s41467-023-42870-7","周期图的同拓扑、多边及序列转化用作者可逆编码作对照。原论文重建口径与当前 v4.0.2 后端不混用。","https://github.com/xiaohang007/SLICES"),
    ("S02","You 等，GraphRNN，ICML 2018","https://proceedings.mlr.press/v80/you18a.html","分层学习节点和边的顺序分布，深度自回归图生成已有先例。S02 若要原创需可识别的商空间机制。","https://github.com/snap-stanford/GraphRNN"),
    ("S03","Guo、Pleiss、Sun、Weinberger，On Calibration of Modern Neural Networks，ICML 2017","https://proceedings.mlr.press/v70/guo17a.html","温度校准在分类基准改善置信度。这里仅作单事件温度缩放基线。论文专属实现未核实。","https://arxiv.org/abs/1706.04599"),
    ("S03","Glasserman、Yao，Some Guidelines and Guarantees for Common Random Numbers，Management Science 1992","https://pubsonline.informs.org/doi/abs/10.1287/mnsc.38.6.884","共同随机数以指定耦合产生相关性，方差性质依赖单调性等条件。P110 的共享 uniform 区间交集是该原理的具体应用。作者代码未核实。","https://business.columbia.edu/sites/default/files-efs/pubfiles/4261/glasserman_yao_guidelines.pdf"),
    ]
    return mt(["方向","原始研究","机制、实验和重叠","论文","源码或出处"],[(a,b,d,link(c,"原文"),link(e,"核查")) for a,b,c,d,e in studies])

def ledger():
    rows=[]
    for p in sorted((ROOT/"logs").glob("*.resources.txt")):
        item={"phase":p.name.split(".resources")[0],"GPU_h":0}
        for field,k in (("User time (seconds):","cpu_user_s"),("System time (seconds):","cpu_sys_s"),
                        ("Elapsed (wall clock) time (h:mm:ss or m:ss):","wall"),("Maximum resident set size (kbytes):","rss_kib"),
                        ("Exit status:","exit")):
            for line in p.read_text().splitlines():
                if field in line:
                    item[k]=line.split(field)[1].strip()
        rows.append(item)
    table(ROOT/"P173_Compute_Ledger.csv",rows)
    return rows

def report():
    hist=read(DATA/"history.json")
    cert=read(DATA/"formal_certificate.json")
    raw=read(DATA/"formal_abstraction.json")
    proj=read(DATA/"formal_projection.json")
    learn=read(DATA/"formal_learn.json")
    refine=read(DATA/"formal_refine.json")
    clocks=read(DATA/"timing.json")
    toy=read(DATA/"probability_toy.json")
    cal=read(DATA/"probability_calibration.json")
    s2=read(DATA/"s02.json")
    more=read(DATA/"supplements.json")
    workloads=clocks["board"]
    f01_baseline=cert["metrics"]["exact_hnf_us"]
    f01_build=cert["metrics"]["construct_us"]
    f01_verify=cert["metrics"]["verify_us"]
    f01_over=(f01_build+f01_verify)/f01_baseline-1
    f03_gain=1-proj["medians"]["ProjectedMasks"]/proj["medians"]["Masks"]
    f04_gain=1-proj["medians"]["CompiledMasks"]/proj["medians"]["Masks"]
    ws=clocks["queue_comparisons"]
    max_queue=max(z["hypothetical_end_to_end_ceiling"] for z in ws)
    gain={m:np.mean([z["hypothetical_end_to_end_gain"] for z in ws if z["method"]==m])
          for m in {z["method"] for z in ws}}
    prob=cal["top_budget"]
    worst=100*more["optimistic_t02_wall_reduction"]
    phase_f={
      "F01":("绕行子格证明携带","STOP",f"160 真图、96 合成、320 破坏注入；证书端到端较 HNF 慢 {f01_over:.1%}。",
             "直接整数 HNF/P96 原生证书","消费者 check 较快，单次生成及验证总成本不占优。",
             ["PASS","PASS","PARTIAL","PASS","FAIL","PASS","PASS"]),
      "F02":("反例驱动约束精化","STOP","P115 32/32、P116 22/22 可读原生失败，零接受样本被拒。",
             "固定按轴必要条件、完整 native 与 P73 闭合预算","只学得固定已有轴条件；晚期过滤，未识别比固定规则更多的失败。",
             ["PARTIAL","PASS","FAIL","PASS","FAIL","PASS","PASS"]),
      "F03":("C2 右语言精确商状态","STOP",f"26,299 个留出前缀，591,918 次后继，零不一致；成本下降 {f03_gain:.1%}。",
             "现有 Masks 缓存和 F04 编译基线","是严格的领域机制但 CPU 未达到 20%，且端点/预测概率不保持。",
             ["PASS","PASS","PASS","PASS","FAIL","PASS","PASS"]),
      "F04":("约束状态增量编译","STOP",f"留出完整回放成本下降 {f04_gain:.1%}，掩码顺序逐项一致。",
             "冻结 C2 区间掩码缓存","组合公式更便宜，收益低于 20%。成熟语法引擎已有类似分块原理。",
             ["PASS","PASS","PARTIAL","PASS","FAIL","PASS","PASS"]),
    }
    phase_t={
      "T01":("异构流水线关键路径调度","STOP","普通双阶段重叠在三个历史臂估计 +19.71%/+7.81%/+2.04%。",
             "普通工作守恒串联流水、隔离 worker、HEFT/SPT/LPT","主要空间来自拆除历史块屏障，常规基线已经利用，完整系统增量未证实。",
             ["PARTIAL","PASS","FAIL","PASS","PARTIAL","PASS","PARTIAL"]),
      "T02":("依赖图上的结果保持取消","STOP",f"960 个请求全部保留；7 条 TOKEN_LIMIT 已跳过，3 个可明确提前拒绝的 P96 作业仅 {more['t02_native_job_s']:.5f}s。",
             "固定终止门、P96 早停、普通 DAG","已有廉价失败路径；取消几何族或超时任务会改变结果语义。",
             ["PARTIAL","PASS","PARTIAL","PASS","FAIL","PASS","PASS"]),
      "T03":("成本预测和批次资源联合调度","STOP",f"跨块成本预测 LPT 模拟 +{100*gain['previous_block_cost_LPT']:.2f}%，按原子数 LPT +{100*gain['size_LPT']:.2f}%，固定模型最大上限 {max_queue:.2%}。",
             "原始队列、长度/原子数组桶、SPT/LPT 及服务 Oracle","估计成本未胜简单原子数排序，GPU 实际启动开销缺失。",
             ["PASS","PASS","PARTIAL","PASS","FAIL","PASS","PARTIAL"]),
    }
    phase_s={
      "S01":("周期图等价类边缘似然","STOP","有限精确例的局部 vs 全局条件化图质量 TV 平均 0.313。",
             "序列 MLE、P63 EML、P105 有限视图、REVA","已知有限目标直接重叠；真实全 E2 提议支持及可验证收益未知。",
             ["FAIL","PASS","FAIL","PASS","PARTIAL","PASS","FAIL"]),
      "S02":("图状态和潜在序列化分层生成","STOP","128/128 逐词可逆，5,096 个带标签事件完整保留。",
             "传统序列模型、N07 固定事件、规范序列 MLE","给同一模型添加确定性图状态是概率重参数化。可逆性未产生独立学习增量。",
             ["PARTIAL","PASS","FAIL","PASS","FAIL","PARTIAL","PARTIAL"]),
      "S03":("约束支持上的条件与配对置信度","INCONCLUSIVE","固定 177 个续作槽新增首步闭合 18 vs 边缘排序 6 vs 独立性排序 18。",
             "冻结 masked/top-p 概率、温度、独立性联合事件排序","共同 RNG 配对事件打分更准，最强同预算简单规则仍没有产出增量；指标局限于首步 EOS。",
             ["PASS","PASS","PARTIAL","PASS","PARTIAL","PASS","PARTIAL"]),
    }
    directions={**phase_f,**phase_t,**phase_s}
    theories={
      "F01":("整数周期绕行格","定义树势 h，所有边的 c_e=t_e+h(u)−h(v) 生成环的绕行格。取列 HNF H，证书以整系数 K 见证 H=CK。逐列三角除法验证 C↪H，等双包含给出 exact lattice。生成时维护 m×m 整系数，最坏 O(m²) 存储加整数位复杂度；证书尺寸为 O(3m)。"),
      "F02":("反例到必要谓词","给定冻结原生终验 V，抽象约束集合 A 的每条新子句取自 V 的可验证必要条件。令 C_{k+1}=C_k∧φ_k，逐轮挑覆盖最多已观察失败的子句。谓词集合有限，最多加一次每条。声音性继承原生必要条件，完备性限保留原生本可接受结构。真实终验仍需下游数值检查。"),
      "F03":("右语言与端点投影","R_b(s) 是状态 s 在至多 b 步可到 EOS 的字面后缀集合。典型 key=(phase,n,C,u,v,header,b)。对 image 把两端并入 C′，pending identity 不再影响标签或后续端点掩码。对 second 若 u∈C 则用 sentinel，v 更新 C∪{v}。相等投影蕴含同有序 A(s,b)，且逐 token 推到同下一投影。归纳得 R_b 相等。"),
      "F04":("掩码符号编译","基于缺失节点数 m=n−popcount(C) 与下界 L(m)=3⌈max(0,m)/2⌉，先按 covered/uncovered 将端点域划作两种阈值。标签在 image 共享同一阈值。并集按原阈值顺序和冻结 token 排序恢复，避免数值并列时的采样顺序变化。"),
      "T01":("两资源 DAG 与临界路径","第 i 块 GPU 结束 G_i=G_{i−1}+g_i；B_i=max(G_i,B_{i−1})+c_i。必要下界 max(Σg,Σc,max_i(g_i+c_i))。P0/ALIGNN 等潜在并行部分保留在观测 c_i，不能再加一次。更改资源同一性会失效。"),
      "T02":("结果保持的取消语义","仅当 C 状态已认证该请求对固定下游产物为 ⊥ 时，以相同失败收据写回；保持请求键、池大小、失败计数与 D4 输入。如果已经进入调用或终态依赖另一个可恢复结果，需等实际完成或保存可复验收据。"),
      "T03":("在线代价预测与排列","历史 pid 独立任务，堆维护 16 worker 的下次可用时间。只用早期块中已观察的原子数/Token 分桶中位工时预测。重建下界 max(max_i d_i, Σd_i/16)。Oracle 能看见实际 d_i，部署预测不能。"),
      "S01":("局部 Mask、全局条件和 E2 黏合","逐步归一化乘积 Q(x)=∏ p(t|s)/p(A_s|s)。全局条件 P(x|L)=p(x)/P(L)。路径特定乘积归一项使两测度不同。两者分别经 E2 推前，单类质量为事件概率和。提议 q 全支撑才有 Z 的重要性无偏估计，log-IS 仍向下偏且截断集合不代表全类。"),
      "S02":("图层和序列层的可辨识性","取 f(x)=G，并明确可逆附带序列秩 z；任意已有序列分布都能重写为 p(G,x)=p(G)p(x|G)。保持两因子原值时图边缘完全不变。应把改变 p(G) 的监督和支持归因给单独机制。"),
      "S03":("共同均匀数下的确定可算事件","首步 EOS 的 CDF 区间 I_t=[Σ_{i<EOS}p_t(i), Σ_{i≤EOS}p_t(i))。共享 U 时 P(B EOS 且 A 不 EOS)=|I_B|−|I_A∩I_B|，独立 U 才是 p_B(1−p_A)。首步 EOS 能关闭当前同 E2 结构。其他边序、终止或重复边路径可能给同 E2。"),
    }

    overlap_scope=category_review()
    hist_scope=f"登记 {hist['old_phase_dirs']} 个旧目录，另串接 N11–N20 共 {hist['inventory']} 行。直接核对 {hist['direct']} 个实际依赖的内容与历史哈希，覆盖调用链、配置、候选和原始 CPU/GPU 收据。其他旧结果按档案和决策登记，不逐个重跑或复哈希所有权重。P146 160 个 Final 未打开。P166 原裁决中 N12、N18 仍为 INCONCLUSIVE，N11 为 IMPLEMENTATION_BLOCKED；本阶段的归档和重定位不改写它们。"
    mk(H/"P167_Historical_Research_Map.md","P167 历史研究空间",hist_scope+"\n\n"+mt(["维度","证据阶段","历史机制","已做重叠层","仍保留的边界"],overlap_scope)+
       "\n\n[逐旧目录与裁决](P0_P166_Registry.csv)｜[直接依赖](../manifests/Frozen_Inputs.csv)｜"+
       link(OLD/"P166_All_10_Directions_Results.md"))
    overlaps=[
        ("F01","P96 已有整数格、周期 lift 和重建证书","对真实绕行格的独立整数双包含证明及构造成本"),
        ("F02","P73/P75 与 N12 固定闭合规则，RAPG P5","从反例选择的原生终验已知必要谓词，非 EOS 规则变更"),
        ("F03","P30 Masks 与 N11/N20","保留字面后缀语言的更细判别条件，不合并图、logits 或模型 KV"),
        ("F04","P30 Mask 区间缓存，P107 批前向","合法端点阈值分块，同有序输出"),
        ("T01","P107–P109 B2、P159S S5、N19","跨设备相位与组间发布屏障，普通流水强基线"),
        ("T02","P120 多保真、P96 guard、B2 cancel","取消后失败收据与 D4 依赖无损"),
        ("T03","B2 资源调度、N01、N19","用历史成本预测重建发布后优先级，固定核心和候选预算"),
        ("S01","P62/P63/P105、N10/N13","直接存在 EML。重新计算不能证明新的训练机制"),
        ("S02","N07/P159 和 P105","公开确定性序列因子分解无新增分布"),
        ("S03","P109/P110 相同状态与配对完成、P65 可靠性","已知共同随机数耦合的闭合事件决策分析"),
    ]
    table(H/"P167_Algorithm_Overlap_Matrix.csv",
          [dict(direction=k,prior=v,delta=w,decision=directions[k][0]) for k,v,w in overlaps])
    mk(H/"P167_C2_Capability_Boundary.md","C2 能力合同",
       "C2 验证已声明端点、周期标签语法、有限字长、最少覆盖成本，以及 EOS 前所有节点覆盖。"
       "重复边被读取并统计，允许的 Token 集本身不依赖整条历史记录的边集。原生 SLICES 额外要求去重后的环路数和轴支持等条件，之后还要运行周期网络基计算。"
       "P96 有单独的整数周期证书与几何族分析。\n\n"
       "冻结 C2 的布尔可达性域、原生终验、重建合法性、模型的序列分布是不同函数。"
       "形式化等价的两条已建前缀可分别得到 native PASS 与 native FAIL。"
       "周期维数秩、H₁ 的自由秩、子格指数也分开定义。保留合法的不连通表示。\n\n"+
       link(E.parent/"p15_20261122/src/constraints.py")+"｜"+link(phase(30)/"src/mask30.py")+"｜"+
       link(E.parent/"repositories/SLICES-v4.0.2/src/slices/core.py")+"｜"+repo(96))
    mk(H/"P167_Unsolved_Computer_Science_Problems.md","还有边界未闭合的问题",
       "经验证可精简的 C2 状态有具体定义，但资源节省受限。跨主机工作阶段存在较大常规并行机会，缺少同步后的逐任务依赖时间线。"
       "冻结模型的 E2 概率需要对所有接受序列和 chart 边缘化，历史只覆盖有限文本或后缀。"
       "在约束采样已有配对 RNG 时，部分终端事件具有精确概率，但无法用于替代真实合格唯一 CIF 的正式收益。")
    mk(H/"P167_Research_Gap_Analysis.md","独立研究缺口",
       "明确可证的是保留 C2 字面右语言的更粗状态，以及共享 RNG 诱导的第一步关闭事件概率。"
       "精确性不能单独替代成本收益。对旧 Final 的要求、模型参数、E2/物理 E3 的桥梁及 D4 的正式护栏沿用旧合同。")

    formal=mt(["原型","实测结果","强对照","结论"],[(a,v[2],v[3],v[1]) for a,v in phase_f.items()])+f"""

F01 的证书逐图中位 {cert['median_bytes']:.0f} 字节，构造 {f01_build:.6f} s，独立验证 {f01_verify:.6f} s，直接 HNF {f01_baseline:.6f} s。160/160 与独立 HNF 矩阵一致，96 个额外有秩/退化合成输入通过，320/320 篡改后的证书被拒绝。同一输入已可由强缓存直接共享，未找到真实多消费者必须重新验证同一格的工作负载。本文的正确性限同一个精确输入给出的 HNF 子格，几何不可由此证明。双方共用森林和残余风绕向量构造，不把上游不同工作计入比较。

F02 固定必要谓词回放中，主队列含 8 个缺失终止，P116 含 46 个；均保留在全体请求分母。参考原生轴支持确为必要。发现的已认证规则就是“缺任一轴的周边活动”。它在 P115 32 个、P116 22 个原生失败上和固定规则同判，未误拒本来成功结束的案例。把它提前到生成前缀仍需要证实任何未来合法边无法修复缺轴。已留下 C2/P73 的现有最短覆盖/EOS 剪枝。

F03 第一面板共 {raw['real']['prefix']:,} 个真实前缀、{raw['real']['successor_edges']:,} 个后继，142 个有限状态在测试字母表下得到 60 种完成语言。C2 状态保持不意味着保留 native 或概率。反例是相同节点和窗口内，一条含零及三个正交平移边，一条把四条边换成重复的零标签边，二者的 C2 合法延续相同，原生判定不同。进一阶压缩的独立 Val 面板将带预算的 key 签名从 {proj['duplicate_signature_groups']['native']:,} 降至 {proj['duplicate_signature_groups']['projected']:,}，缓存 miss 从 {proj['mean_cache_misses']['Masks']:.0f} 降至 {proj['mean_cache_misses']['ProjectedMasks']:.0f}。8 轮中位完整 CPU 回放从 {proj['medians']['Masks']:.4f} s 到 {proj['medians']['ProjectedMasks']:.4f} s，编译分块控制为 {proj['medians']['CompiledMasks']:.4f} s。更粗的权威语义用于归档，阈值保持 20%。

F04 使用固定掩码排序、同 LRU 容量与相同 Token 回放。端到端调度、GPU 时间和结构护栏未重新测。不同运行时间从复现实测小基准读取，不将缓存 miss 变化当为实际 GPU 得益。
"""
    mk(F/"P168_Formal_Methods_Research.md","P168 机制与结果",formal)
    mk(F/"P168_Correctness_Analysis.md","形式化正确性和完备性",
       "\n\n".join(f"## {a} {theories[a][0]}\n\n{theories[a][1]}" for a in phase_f)+
       "\n\nF01 在检查器合同下双包含为充要证明。F02 不把必要条件互换为充要条件，真正通过与拒绝的回归分别保留。F03/F04 在相同窗口字面掩码的范围内同时保留声音性与完备性。"
       "对原生后端、无界生成空间、物理构型不主张完备性。")
    mk(F/"P168_GO_STOP_Decision.md","Formal Methods 裁决","四个当前实现均 STOP。F03 具备最清楚的独立数学合同，留出主要成本门未达。没有正式算力放行。")

    prof=mt(["冻结历史阶段","墙钟合计 s","占原冷批总墙钟"],[
      (label,f"{workloads[key]:.2f}",f"{workloads[key]/workloads['end_to_end_s']:.2%}")
      for key,label in [("GPU_decoder_control_s","GPU 解码含控制"),("CPU_reconstruction_wall_s","CPU/P96"),("P0_wall_s","P0"),("ALIGNN_wall_s","ALIGNN"),("E3_metrics_wall_s","E3/指纹统计"),("D4_readout_s","D4 末端读出")]])
    replay=mt(["历史臂","实际冷隔离秒","普通流水虚拟秒","模拟相对吞吐","同服务量下的乐观上限"],[
        (p["arm"],f"{p['closed_wall_s']:.2f}",f"{p['sim_wall_s']:.2f}",f"{p['modeled_ordinary_overlap_throughput']:+.2%}",f"{p['best_possible_orthogonal_queues']:+.2%}")
        for p in clocks["batch_replay"]])
    timing=f"""历史 P159-S 的 15 个独立冷批，960 请求、统一每批 64，compute-1 解码/compute-2 重建，每批同样 16 个 worker。依据归档块和逐 worker 收据重新校验汇总，未重新生成、重评或计入任何新 GPU 时间。实际历史冷批合计 {workloads['end_to_end_s']:.2f} 秒，共 {workloads['qualified']} 个合格唯一 CIF。

{prof}

阶段存在并行和各自固定冷启动，表内占用不可简单相加。P0 与 ALIGNN 并行发生，由较慢 P0 路径决定评价段可见服务量。逐请求队列、跨主机的 I/O 等时钟和 GPU/CPU 实际利用率不可从已有收据完整分解。完整链主要受 CPU P96 加必要属性评价限制。每个块尺度的请求特征、时长及输出身份在原始表。

## T01 双资源发布

{replay}

该表基于两条资源时间线假想无额外 I/O 和排队干扰，比较历史的跨批屏障与普通工作守恒流水。BWC 的可见机会主要来自取消屏障。较快两个解码臂的普通流水理论上限低于 10%。与 B2 同硬件的新有并发整线甚至实际 CPU 运行都没有做，比例不能写成 10% 以上的独立收益。

## T02 同结果取消

{clocks['timed']} 个收据有真实重建调用，7 个 TOKEN_LIMIT 已由冻结入口跳过。逐请求身份、状态、固定候选分母全部保留。3 个真实 P96 INVALID_STRUCTURE 仅有 {more['t02_native_job_s']:.6f} 秒，全部从关键路径消除的宽松比例为 {worst:.5f}%。参数化族/数值失败的早筛需要另有合法证据。用事后已知 TIMEOUT 或数值失败在执行前取消会把信息泄漏及失败分母带入收益。

## T03 重建的有界优先级

强对照包括原始收据顺序模拟 FIFO，按原子数 LPT/SPT、早期块预测 LPT/SPT、真实服务 Oracle LPT/SPT。9 个晚期块上，在保留实际非重建阶段的假想整线中，成本预测 LPT 平均 +{100*gain['previous_block_cost_LPT']:.2f}%，简单原子数 +{100*gain['size_LPT']:.2f}%，真实服务 Oracle LPT +{100*gain['service_oracle_LPT']:.2f}%。以最大单任务和工作量/16 作下界，在该冻结模型各块的最大机会 {max_queue:.2%}。这条边界仅适用于选定的重建阶段内部排序，不覆盖新调度对网络和重建实际时延的影响。FIFO 为收据表顺序的明确对照，不能假称为原队列真实到达顺序。未在 GPU 侧做 online length bucket。"""
    mk(T/"P169_Test_Time_Compute_Research.md","P169 关键路径与资源调度",timing)
    mk(T/"P169_Resource_DAG.md","资源 DAG",
       "生成加载与解码 → 序列读出和输入检查 → CPU P96 → 每请求几何校验 → P0 与 ALIGNN 代理并行 → 目标池中 E3 与指纹 → D4 决策。"
       "渲染发布前保证固定 8 个候选的成功/失败键完整。CPU 无法在上一个块仍占用同一 worker 时执行另一个块的重建。"
       "确定早终止的请求依然写出同状态收据。历史依赖同用原计时，未恢复的等待为空。")
    mk(T/"P169_GO_STOP_Decision.md","Test-time Compute 裁决","T01、T02、T03 作为第二算法 STOP。普通 B2 与独立 worker 不重做。本轮未获得强调度对照上的独立完整系统收益。")

    tabcal=mt(["事件","方法","N","Brier","NLL","ECE"],[(a["level"],a["method"],a["n"],f'{a["brier"]:.5f}',f'{a["nll"]:.5f}',f'{a["ece"]:.5f}') for a in cal["scoring"]])
    ci=cal["paired_vs_marginal_crystal_ci"]
    ex=more["probability_shared_minus_independent"]
    stext=f"""S01 的 48 个一位点周期图小模型各有 39 条合法路径与 7 个边集合，合法局部重归一和全局条件后推向同一图空间，二者平均 TV {toy['mean_tv']:.3f}，最大 {toy['max_tv']:.3f}。随机均匀提议抽 4 个视图的相对绝对误差中位 {toy['median_uniform_IS_relative_error']:.1%}，就在已知全支持的有限控制上。P105 的相同 238 结构每 seed 两视图是真实序列质量的有限求和，不能认作全 E2 概率，也不能据此声称多路径总质量与路径数的因果关系。P63 复验条件与 REVA 也与该训练目标有直接重叠。

S02 的 {s2['serialized_roundtrip']} 条独立 Validation 图的端点、方向、平行边和平移标签都已逐词回环。编码包含 {s2['edge_records']:,} 条边、{s2['parallel_endpoint_pairs']:,} 个存在多重边的端点对统计和 {s2['self_images']} 条自镜像边。保留排序与方向辅助变量才可精确逐词回环。当前阶段没有训练一个可独立改变 p(G) 的结构生成器。

S03 读取 P110 同一 checkpoint 的 96 个 Pilot 晶体、237 个独立 Test 晶体。Pilot 有 {cal['pilot_rows']} 个视图与 RNG 请求，Test 有 {cal['test_rows']:,} 个，共 {cal['test_pair_rows']} 个共享 RNG 的 A/B 对。一一核对前缀 SHA、合法掩码、采样掩码并重算相同 U 检查首步 EOS。实际采样以温度 0.9 和日志记载 top-k/top-p 支持为准。首步测试成功的实际事件率 67.93%。Pilot 拟合的温度在固定采样支持上没有改善强校准基线。简单频率在 ECE 上可更低，Brier 和 NLL 却明显更差，所以不会仅用 ECE 判断。

{tabcal}

配对事件“仅 B 首步关闭”在 Test 出现 18/711。相对错误的独立性近似，共享 RNG 精确区间的 Brier 差 {ex['brier']:+.5f}，按晶体配对的 95% CI [{ex['brier_ci'][0]:+.5f}, {ex['brier_ci'][1]:+.5f}]，NLL 差 {ex['nll']:+.5f}。固定 {prob['fixed_B_budget']} 个 B 槽时，区间法捕获 {prob['prob_shared']}，边缘 p(B) {prob['prob_B']}，按 hash {prob['hash']}，独立性联合排序 {prob['prob_independent']}。与边缘排序的差为每对 +{100*cal['paired_vs_marginal_mean_delta_by_crystal']:.2f}pp，晶体聚类 95% CI +{100*ci[0]:.2f} 至 +{100*ci[1]:.2f}pp。同预算强基线和本算法均取完 18 个事件。两视图 logits 已经物化，该回放未减少访问冻结模型的次数。该置信区间描述固定模型条件下的 237 个晶体，不是训练 Seed 的方差，后验试验也不能当作材料系统护栏。全 E2 事件、自由长路径的实际效用和端到端成本保持未核查。"""
    mk(S/"P170_Structured_Probability_Research.md","P170 概率模型和档案诊断",stext)
    mk(S/"P170_Equivalence_Class_Analysis.md","结构类概率与有限重排",
       " E2 保留带元素标签的周期商图节点、周期平行边和整数平移。等价类允许合法节点重编号、取向、整数规约与基变换，商图判定不从结构指纹近似得到。"
       "48 个 toy 图限制一个节点和有限允许标签，以字面路径完成后按类累加。同时分别保留序列概率、局部 Mask 路径质量与已知类的总和。"
       "真实数值来自 P105 固定两视图。P109 的 256/237 冻结比较仅说明已验相同前缀结构下局部预测漂移。"
       "P110 完成实验仍按旧的质量判定归档。\n\n"+repo(105,"reports/P105_final_decision.md")+"｜"+
       repo(109,"reports/P109_GO_STOP_Decision.md")+"｜"+repo(110,"reports/P110_GO_STOP_Decision.md"))
    mk(S/"P170_Probability_Correctness.md","概率空间及评价事件",
       "\n\n".join(f"## {a}\n\n{theories[a][1]}" for a in phase_s)+
       "\n\nS01 同 E2 多路径只在同一条件和同一分布内合计，禁止乘重复奖励或用直方图估计全类概率。"
       "S02 字典化属于图与序列条件的分解。S03 采用既定共享 uniform。在经过掩码和截断后做区间交，事件标签是第一自然 EOS，不是贪心下一词对错。")
    mk(S/"P170_GO_STOP_Decision.md","概率研究裁决","S01/S02 的定义与历史主要路线重复或不足以产生可测增量。S03 保留为 INCONCLUSIVE 的概率分析，未超过强对照的实际固定预算结果。")

    matrix=[]
    for k,(title,state,ev,base,reason,gates) in directions.items():
        matrix.append(dict(direction=k,problem=title,result=state,main_evidence=ev,fair_control=base,obstacle=reason,
                           **{f"G{i}":v for i,v in enumerate(gates)},P172="NOT_RUN"))
    table(C/"P171_Candidate_Comparison.csv",matrix)
    retained=[k for k in ("F03","T01","T03","S03") if k in directions]
    proto=[r for r in matrix if r["direction"] in retained]
    table(C/"P171_CPU_Prototype_Results.csv",proto)
    table(C/"P171_Gates.csv",matrix)
    table(ROOT/"P173_CPU_Prototype_Results.csv",matrix)
    table(ROOT/"P173_Strong_Baseline_Comparison.csv",
          [dict(direction=k,baseline=v[3],evidence=v[2],deployment="NOT_RUN",scope=v[4]) for k,v in directions.items()])
    table(ROOT/"P173_Historical_Overlap_Audit.csv",
          [dict(direction=k,historical_prior=v,new_scope=w,decision=directions[k][1]) for k,v,w in overlaps])
    for folder,fname,some in ((F,"P168_Formal_Candidate_Comparison.csv",phase_f),(F,"P168_CPU_Pilot_Results.csv",phase_f),
                             (T,"P169_CPU_Pilot_Results.csv",phase_t)):
        table(folder/fname,[r for r in matrix if r["direction"] in some])
    bounds=[
      ("F01","单次总成本",f"{f01_over:+.2%} extra","实测，不是一般理论上界"),
      ("F02","可分离原生失败","32/2488 与 22/3026","终点已知必要条件，后续修复可达性未测"),
      ("F03","真实掩码 replay",f"{f03_gain:.2%} saved","固定预算与同输入，含过路状态开销"),
      ("F04","完整回放",f"{f04_gain:.2%} saved","强冻结 mask cache"),
      ("T01","普通两阶段队列","+23.58%/+9.66%/+2.58%","虚拟无额外冲突上界，按 BWC/E1C/E2"),
      ("T02","安全取消已能识别的 P96 原生失败",f"{worst:.5f}% of wall","已计时的三个失败收据；绝对增量乐观边界"),
      ("T03","重建任务重排序上限",f"{max_queue:.2%} max","九块最大，固定假想服务条件"),
      ("S01","完整结构边缘似然","未知","有限枚举可达，真实全支撑不可辨"),
      ("S02","从原序列模型精确换变量","0 改变边缘分布","在相同两因子时精确"),
      ("S03","特定事件已知已观测上限","18/711；强基线捕获 18","固定 logged Test 和 177 槽"),
    ]
    uu=[dict(direction=a,metric=b,value=c,bound_type=d) for a,b,c,d in bounds]
    table(ROOT/"P173_Theoretical_Upper_Bounds.csv",uu)
    table(T/"P169_Cost_Upper_Bounds.csv",[r for r in uu if r["direction"].startswith("T")])
    mk(C/"P171_Theoretical_Upper_Bounds.md","P171 上限与代价",
       mt(["方向","指标","值","范围"],bounds))
    main=mt(["方向","问题","实测或实证","状态"],[(r["direction"],r["problem"],r["main_evidence"],r["result"]) for r in matrix])
    mechanism=mt(["方向","独立性判断","强对照","现有证据边界"],[(k,v[4],v[3],v[1]) for k,v in directions.items()])
    mk(C/"P171_Independent_Mechanism_Audit.md","独立机制",mechanism+
       "\n\n比较池是 F03、T01、T03 和 S03，每领域上限三项。其他六个原型停在领域筛查。"
       "F03 的证明相对旧 key 具有明确新效应，实际费用未过门。T01 常规流水工程价值与原创机制分开。S03 的可识别统计更强，固定工作结果与独立性排序打平。")
    mk(C/"P171_GPU_Gating_Decision.md","P171 七门裁决",
       "Gate 0 历史查重、Gate 1 真实问题、Gate 2 独立机制、Gate 3 CPU 正确、Gate 4 上界、Gate 5 强对照、Gate 6 数据。"
       "没有同行全部通过。所有新 GPU/P172 完整系统执行均为 NOT_RUN。\n\n"+link("P171_Gates.csv"))
    mk(PILOT/"P172_Pilot_Decision.md","P172 正式 Pilot",
       "**NOT_RUN。** 未出现七门齐过的新方向，P172 样本、训练 Seed、实际 GPU 时间均为零。"
       "保留已做的真实档案统计、有限小图认证与可复现 CPU 基准。")
    mk(ROOT/"P173_Formal_Methods_Review.md","形式化方法综述与实验",formal+"\n\n"+link(F/"P168_Correctness_Analysis.md"))
    mk(ROOT/"P173_Test_Time_Compute_Review.md","异构资源与执行调度综述",timing+"\n\n"+link(T/"P169_Pipeline_Profiling.csv"))
    mk(ROOT/"P173_Structured_Probability_Review.md","结构化概率结果",stext+"\n\n"+link(S/"P170_Probability_Correctness.md"))
    mk(ROOT/"P173_Candidate_Problem_Definitions.md","十个问题定义与评价门",main+
       "\n\n形式化 ≥20% 求解或检查成本。调度 ≥10% 端到端同质量吞吐或成本。概率准确性须独立改进实际生成/搜索。"
       "计数保留候选、唯一结构及目标组级。正式几何和属性护栏未用 toy 或计时模拟代替。")
    mk(ROOT/"P173_Mathematical_Formulations.md","形式模型、资源模型与概率公式",
       "\n\n".join(f"## {k} {q}\n\n{d}" for k,(q,d) in theories.items()))
    mk(ROOT/"P173_Literature_Novelty_Audit.md","经典与 2021–2026 年相邻工作",
       "访问日期 2026-12-03，使用原始论文与可核实项目入口。作者代码未核实的事项标出。项目只比较相同的机制与协议，外部论文数值不用于本次实验裁决。\n\n"+literature())
    mk(ROOT/"P173_GPU_Pilot_Results.md","GPU 与正式系统 Pilot",
       "P172 **NOT_RUN**。本轮预算 12 GPU·h，实耗 0 GPU·h。无新训练模型、无 GPU 生成或新材料代理评价。"
       "BWC/E1C/E2 是旧基线的档案队列，P169 新结果仅为 CPU 回放。")
    mk(ROOT/"P173_Independent_Mechanism_Analysis.md","独立计算机机制区分",mechanism)
    resources=ledger()
    cpus=sum(float(x.get(a,0)) for x in resources for a in ("cpu_user_s","cpu_sys_s"))
    mk(ROOT/"P173_Compute_Cost_Summary.md","资源账本",
       f"本轮 GPU 为 0 GPU·h。compute-1 上各 CPU 程序的用户态与系统态计时总和 {cpus:.2f} 秒，可重叠进程的墙钟不能直接相加。"
       "P169 冷批旧数据 {0:.2f} 秒只作证据，单列保留。审计、HNF 和时间表首轮的接口异常日志保留，修正不改变科学阈值。".format(workloads["end_to_end_s"])+
       "\n\n"+mt(["任务","墙钟","CPU 用户秒","系统秒","峰值 KiB","退出"],[(x["phase"],x.get("wall",""),
         x.get("cpu_user_s",""),x.get("cpu_sys_s",""),x.get("rss_kib",""),x.get("exit","")) for x in resources]))
    mk(ROOT/"P173_Claim_Evidence_Matrix.md","可写结论对照",
       mt(["范围","已可复核","证据","局限"],[
          ("形式","C2 有更粗保未来字面语言的状态，原生终验仍可不同",link(F/"P168_Correctness_Analysis.md"),"未达到 20% 成本门"),
          ("执行","重建/P0 主导冷流水，批屏障有常规重叠机会",link(T/"P169_Pipeline_Profiling.csv"),"阶段重叠是假想回放，未证明超越 B2"),
          ("图概率","有限图上局部约束和全局条件分布不同，真实全 E2 未获得",link(S/"P170_Exact_Marginalization_Results.csv"),"不能从小图 TV 推断真实偏差大小"),
          ("配对校准","共享均匀数改变闭合事件概率，独立强排序同样捕获所有 18 次",link(S/"P170_Fixed_Work_First_EOS_Choices.csv"),"没有晚期、质量、吞吐或训练种子证据"),
       ]))
    rank=[("F03","数学定义最清楚，独立投影有证明及强对照；时间门失败。"),
          ("S03","概率诊断最强，强决策对照产出打平。"),
          ("T01","有真实系统瓶颈，普通跨阶段流水可解释主要机会。"),
          ("T03","简单规则及界限均更有说服力，新增调度停止。")]
    mk(ROOT/"P173_Final_Innovation_Ranking.md","排序与论文位置",
       "以下按已证的机制清晰度和剩余可测选项排序。全部未进入正式创新得分。\n\n"+
       mt(["顺序","方向","证据与局限"],[(str(i+1),k,m) for i,(k,m) in enumerate(rank)])+
       "\n\n论文保留 A1/C2 作为已验证计算机创新，D4 放在完整系统，F03 可作为形式化附录或方法分析。"
       "当前不存在足够证据并列写第二个独立算法创新。应进入定稿与导师确认。")
    mk(ROOT/"P173_GO_STOP_Decision.md","P173 最终裁决",
       "**STOP 本批第二创新点搜索，转论文定稿和导师确认。** 九个方向 STOP，S03 INCONCLUSIVE，P172 未放行。"
       "成果可写为 C2 的精确定义、失败归因、整线瓶颈与结构级概率边界。只有取得强基线上的独立收益才重开。\n\n"+main)
    mk(ROOT/"P173_Optional_Formal_Confirmation_Protocol.md","可选独立确认",
       "当前为 NOT_RUN。预留的严谨测试需先确认本轮不满足的门。F03 若在新条件候选和相同 C2 后端上证明全 CPU replay ≥20% 成本缩减，"
       "可独立冻结同模型同数据协议并衡量端到端。T01 仅在同 B2+普通跨阶段流水仍可预期 ≥10% 时建设 H20/CPU 同步收据，"
       "含每阶段队列、每请求 P95、稳定性和全分母。S03 需要定义真正关心的 multi-step E2 或 D4 任务决策，保留独立性同预算强对照。"
       "主要终点须在新结果前锁定。正式训练至少三个独立 seed，每臂每解码每 seed 不少于 300 条，Pilot 不少于 96。"
       "独立组成或目标组为统计单位，配对 CI、多重校正和失败分母并行登记。算力上限为 12 GPU·h，P172 阶段上限 8.5。")
    answers=[
      "历史覆盖表示、合法性、全局约束、顺序、搜索、分布、选择、数据效率、Transformer、推理、CIF、等价关系与评价 13 组问题。见 P167 详细档案。",
      "C2 证明局部端点与窗口闭合，原生环路条件、轴支持、数值基与几何成形需要独立验证。存在相同右语言但 native 一过一不过的反例。",
      f"绕行子格可精确发证，160 真图及 320 篡改检查。单生产/校验成本比精确 HNF 高 {f01_over:.1%}；未找到足够省钱的独立消费者工作负载。",
      "本轮学得固定轴支持规则，32/32 与 22/22 只验证了原生已有判据，未证明有超过固定 C2 加早验证的收益。",
      f"冻结的 P159-S 冷批主要受 P96 ({workloads['CPU_reconstruction_wall_s']/workloads['end_to_end_s']:.1%} 独立阶段墙钟) 和 P0 代理 ({workloads['P0_wall_s']/workloads['end_to_end_s']:.1%}) 支配。",
      "仅证明普通跨块流水能利用部分历史空挡。没有真实新 B2 端到端优势。",
      "T01 相对常规流水没有额外被证实的机制。T03 的历史成本预测弱于按原子数排序。",
      "小图局部归一化与全局条件后验的 E2 推前 TV 平均 0.313。真实模型已经有有限视图/下一词差异，真实全 E2 偏差量尚不可辨。",
      "小域精确可算。真实等价类存在阶乘级视图与图表支持缺口，低成本全类似然未经证实。",
      "共同 RNG 令首步事件概率更准确，固定 177 槽与简单独立联合规则同为 18 个事件。未证明能改善最终生成决策。",
      "F03。相同预算下能用逐词后继同余定义并证明对 C2 保持字面右语言。",
      "F03 有直接冻结的 mask CPU 对照，T03 有等 worker FIFO/SPT/LPT 基线。",
      f"T02/T03 有可解释的局部上界。本试的 T03 重建重排最大假想整线收益 {max_queue:.2%}。",
      "形式化和已存配对 logits 是当前资源下最易检验的两个问题。都不需要 GPU。",
      "F03 最具明确独立机制的证据。结构概率的区间解析是已知共享随机数的可检验应用。",
      "本轮没有在最强同预算对照上得到经确认的实际生成或系统收益。",
      "没有。七道门都通过的候选数量为 0。",
      "建议关闭本批搜索，定稿并与导师确认。保留 C2、D4 与证伪证据，不以运行更多 Pilot 替代科学门。"
    ]
    full=main+"\n\n## 十八个研究问题\n\n"+"\n".join(f"{k+1}. {v}" for k,v in enumerate(answers))
    mk(ROOT/"P173_All_Research_Directions.md","三领域十问题总览",full)
    mk(FINAL/"P173_Research_Questions.md","十八问与证据范围",full)
    mk(ROOT/"README.md","P167–P173 计算机算法重新定位",
       "**STOP。本轮没有能进入独立正式确认的第二创新点。** 九项 STOP、一项 INCONCLUSIVE，0 GPU·h。\n\n"+
       "｜".join(link(p) for p in ("P173_All_Research_Directions.md","P173_GO_STOP_Decision.md","P173_Claim_Evidence_Matrix.md",
        "P173_Compute_Cost_Summary.md","SHA256SUMS")))

if __name__=="__main__":
    assert_cpu()
    report()
