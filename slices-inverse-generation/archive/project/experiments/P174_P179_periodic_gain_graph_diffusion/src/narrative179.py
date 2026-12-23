"""Interpret CPU evidence separately from claims about full generating models."""
from core179 import *
from lit179 import rows as lit_rows

def lk(p,l=None):
    return f"[{l or Path(p).name}]({p})"

def mt(h,rows):
    return "\n".join(["| "+" | ".join(h)+" |","|"+"|".join("---" for _ in h)+"|"]+
        ["| "+" | ".join(str(z).replace("|","\\|") for z in row)+" |" for row in rows])

d=read(DATA/"audit.json")
g=read(DATA/"gauge_tests.json")
q=read(DATA/"chart.json")
u=read(DATA/"chart_recovery.json")
p=read(DATA/"probability.json")
e2=read(DATA/"e2.json")
b=read(DATA/"reverse_boundary.json")
h=read(DATA/"history.json")
pm=read(DATA/"permutations.json")
tiny=read(DATA/"domain_controls.json")
v=d["counts"]
metrics=p["metrics"]
tvr=(min(x["restricted_stepwise_TV"] for x in metrics),max(x["restricted_stepwise_TV"] for x in metrics))
tvm=(min(x["final_MAP_TV"] for x in metrics),max(x["final_MAP_TV"] for x in metrics))
rank=csv_rows(PHASE[175]/"P175_Periodic_Rank_Distribution.csv")

history=f"""P167 历史登记 {h['inherited']} 行，追加 P167–P173 十项，本轮对 {h['verified']} 项实际依赖重新计算 SHA。登记复用历史结论，重点直接读取如下算法、数据、配置和裁决。只核验所用的关键资产，其余历史权重未逐个重算。同时保留原始 P60/P61-C 和各阶段旧结论，P146 的 160 个 Final 未打开。

| 历史 | 所核对机制和边界 |
|---|---|
| P60 / P61-C | 已做 SLICES 掩码扩散、完整边联合去噪及推理约束投影。P61-C 以原冻结 C2 已生成池为起点，新增编辑弱于等时重采样，此处研究全新商图及部分图选规。 |
| P109 / P110 / P111–P119 | 边序会影响自回归分布，端点质量效应与预测分布分开。C2/D4 为既有解码和选择，本轮仅用于统一读出/对照。 |
| P123 / P124 | 标准方向、周期多重边、选规、环向量、SNF 和 Cartesian 验证早已存在，不能重复报创新。 |
| P141–P146、N01–N10、N05/N07/N03 与 P159–P159S | 保持条件、计算预算、固定周期事件、边序、图结构重构等老对照。PEAR 不是本轮模型。 |
| P160–P166、P167–P173 | N11 的等价类、N12 的可达性、N13 计数、N15 文法、N17 搜索和 F03/S01/S02/S03 的条件分布边界已登记。 |

{lk(prior(60)/'reports/P60_equal_compute_comparison.md')} · {lk(next(EXP.glob('P61C_*'))/'reports/P61C_joint_probability_formulation.md')} · {lk(prior(124)/'src/gauge124.py')} · {lk(prior(159)/'P159_Contribution_Boundary.md')} · {lk(V166/'P166_GO_STOP_Decision.md')} · {lk(OLD/'P173_GO_STOP_Decision.md')}
"""

lit=lit_rows()
novelty="""通用图离散扩散、每步约束投影和周期网络生成都有直接先例。DiGress 的 E_ij 每对端点只选一个类别。它可以扩成整数位移多通道；原实现没有无穷整数规约的分类支撑和周期多重边。WyckoffDiff 把空间群与 Wyckoff 占位写成 D3PM 状态，擅长表达对称性先验，原始模型不生成有符号整数周期键。PGD-VAE 已在周期图上学习局部邻域与全局重复关系。NSPSG 的作者仓库是 ConStruct/LayerDAG 的离散投影与 SMT 加神经近似，覆盖广义“离散扩散后硬投影”。其 PMLR 全文 PDF 本轮未能载入，机制依据官方摘要和公开实现入口，未把 README 的百分点与论文摘要数值相混。ConStruct 与 PRODIGY 也已有分别使用吸收边删除与逐步投影的近邻。

按周期图、整数 gain/voltage、switching/cycle、离散去噪和原生读出的组合检索，本轮没有找到同样的完整有色整数增益商图反向及 SLICES 对接。此结果属于有限查新。CrystaLLMGen 的精确名称未认证，核实的是作者明确公开的自回归 CrystaLLM。只有正确处理部分轨道的概率与独立的同预算实际收益才能立项。一般性投影、图多重边和图周期本身均已有文献。访问日期 2026-12-03。

"""+mt(["研究","论文、源码","表示","正向","反向","约束","论文效果/计算","与本次区别"],
  [(z["id"]+" "+z["venue"]+" "+z["year"], lk(z["primary_URL"],z["authors"])+(f" · {lk(z['official_code_or_primary_entry'],'源码或项目')}" if z["official_code_or_primary_entry"] else ""),
    z["representation"],z["forward"],z["reverse"],z["constraints"],z["quality_efficiency_from_source"],z["delta_to_PGD_Diff"]) for z in lit])

defn="""把 lift 的顶点写作 (u,m)，m∈ℤ³。原生边 (u,v,t) 表示 (u,m) 到 (v,m+t)。反向是 (v,u,−t)。与 P124 相同，采用行向量 f、H，实际边向量为 (f_v+t−f_u)H。把位点改为 f'_i=f_i+φ_i，令 t'=t+φ_u−φ_v，两偏移抵消。图上相应的 lift 同构为 (u,m)→(u,m−φ_u)。沿带方向闭环的 φ 项逐项相消，因此保留非零绕行。保持 H' = UH 时，在行向量约定 n' = nU⁻¹。列向量记法可将变换方向通过重新定义 U 对齐，不能照搬到原生行向量。GL 与顶点切换不同，也未允许超胞索引改变。

对同一有向基比较整数环向量，换树后比较其列 HNF 子格。SNF 给出不变因子。合并和每分量有各自的整数周期秩，普通环空间维数 E−V+c 不同于增益的秩。具有相同 SNF 的合成非同构例已登记。

数据语义有两层。Strategy 4 对逆向非自环交换端点并取负，把相同 (u,v,t) 归并。自镜像 u=v 时不合并 +t/-t。保留原始 SLICES 文本、tuple 原序、原生有符号的唯一记录。物理 E2 视图才把无向自镜像对视为同一 lift 关系，不能把折叠视图直接交给原生后端。零环、±自镜像及真正不同图像的平行边不混在一个类别中。\n\n"""+lk(PROJ/"repositories/SLICES-v4.0.2/src/slices/core.py","SLICES 源码 298–332, 471–558")+ " · "+lk(prior(124)/"P124_Coordinate_Gauge_Audit.md")

facts=f"""24,324/24,324 逐词无损回读，{v['records']:,} 条原生记录均保留。{d['native_parser_samples']} 个分散抽样图直接核对原生 parser。真实多重边 {v['distinct_multi_cases']:,}/{d['rows']:,}（{v['distinct_multi_cases']/d['rows']:.2%}），含自镜像边 {v['self_cases']:,}，全量无完全重复记录、相反自镜像对或零自环。原生与物理视图的合成区别另行通过。{v['connected_graphs']:,} 个连通；最多 6 分量。合并秩 0/1/2/3=8/62/784/23,470。最大分量秩在 1 个图上与合并秩不同，6 个满秩子格非原始（指数 2 五例，指数 3 一例）。旧 PGCD P4 的 2,379 条全秩队列具有不同的来源，不移用其比例。

P124 的 {g['cases']} 个参考图逐案核对原生、有向循环及 HNF。{g['gauge_trials']} 次随机规约的 Cartesian 误差最大 {g['max_cart']:.3g} Å。另做等量整数换基对应的 SNF 核对、{pm['node_cases']} 个节点 reindex 反演、{pm['slot_kernel_certifications']} 个 toy 槽置换核检查。原始标签 27 种，森林规约后 {d['tree_labels']} 种，分量绝对值最大 {d['tree_max']}。{v['tree_chart_OOV_graphs']:,} 个图、{v['tree_chart_OOV_edges']:,} 条边至少涉及越过原始词表的标签。
"""

dataid=f"""源数据 SHA 为 {d['source_sha']}。原历史分折为 Train {d['split_hist']['Train']:,}、Validation {d['split_hist']['Validation']:,}、Calibration {d['split_hist']['Calibration']:,}，不能把全部当训练。以简式复核每个元素块，同简式映射到同记录键。{d['composition_count']:,} 个经验式跨原折交集为 0，CIF SHA 跨折交集为 0。有色 E2 等价保持元素计数和经验式，因此该证据排除了跨折图等价泄漏。在同组成内对可能匹配的图做 {e2['pair_tests']} 次有色周期图精确判定，确证 {e2['counts']['EQUAL']} 次合并，{e2['counts']['UNKNOWN']} 次工作上限内未判定。{e2['groups']:,} 个代表是带未决比较的登记数。未知组排除在拟估计的独立配对设计之外。

绑定历史 Test 口径的已见组成跨折样本不存在。Train 中有 {e2['train_same_composition_disjoint_E2_groups_potential']} 个组成包含多个已拆分 E2 类，可规划 PGD-Diff 专用的嵌套留出，必须保持所有等价类同折、且不覆盖原分折。未见组成功效另估。Calibration 是已用于历史研究的开发资源，不当作全新独立验证。没有训练或发布 Discovery Test，P146 Final 保持封存。
"""

sizes=csv_rows(PHASE[175]/"P175_Representation_Sizing.csv")
representation="""CPU 原型优先用带 NULL、MASK 与有效 (u,v,t) 的周期事件集合，固定元素块与原子数。129 是实际观察到的最大事件数，属于当前数据和历史读出窗口。变长需要显式 NULL 与 MASK，样本可通过事件槽位排列等变的网络建模。向量嵌入不会自然具有整数选规等变性。保留清洁可见图的边、同一张正在变化的图表和可比较的合成绕行，而不用干预前不可见的完整图树作为特征。下表展示边存在性张量强基线的大小。对 20 个节点，含自环 210 对 ×27=5670 个二值位置。它在该唯一边语域可无损表达；沿每个位置只设一个类别的普通邻接不能保留多平移标签。事件域若对每一槽直接张开全部 5670 类，粗上界是 129×5670 分数。联合域的完整性与实际内存都须实测。

"""+mt(list(sizes[0]),[tuple(z.values()) for z in sizes])+"""

同元素重新编号和全节点合法重编号在当前原型回读均验证。规范化、节点置换增强、集合网络、Graph Transformer 的训练对比均 NOT_RUN。固定标签嵌入是 D0/D1 强对照。任意整数嵌入避免 OOV 但不保证 equivariance；周期绕行在正确的可见森林上计算，可作为候选不变量，因为闭环不存在时不提供对应信息。原生格式 OOV 直接报错，禁止用截断替代换规。少量有确证的有限增强不能当完整选规不变性。
"""

diffusion=f"""## 正向与反向

设状态是交换性周期事件槽位。节点和组成固定。对尚未 MASK 的现有类别（含 NULL），以 β_t 置 MASK，以 1−β_t 保持。MASK 本身吸收。标准离散后验
q(x_(t−1)|x_t,x_0) ∝ Q_t[x_(t−1),x_t] Q̄_(t−1)[x_0,x_(t−1)]。
独立二值 incidence+MASK 为固定图表对照。两者在有限类别中合法随机，任意 ℤ³ 选规却不保持固定标签维度；剪切反例已保留。事件全遮蔽与顶点规约可交换，因此先依同一 erasure tape 遮蔽，再对**可见图**做规约，会给同一 quotient law。槽位置换和同样日程可交换。

8 个坡度不同的四槽有限问题用 ℤ/3ℤ 进行精确穷举，共 {sum(x['checked_transition_laws'] for x in metrics):,} 个转移行。位集与逐状态积核对，先把同轨道前驱概率合并，再由 q_t(z_t) 作 Bayes 归一化。轨道等变的 TV 最大 {max(x['gauge_tv_max'] for x in metrics):.1g}。ℤ/3ℤ 用于枚举，真实整数域的 Gauge、基变换、平行边在 P175 单独验证。这个理论及小域后验先例并不验证真实学习器。

## 真正的失败

全图先选生成树后遮挡会留下取决于隐藏边的规约标签。两个只剩同一条真实可见边的图可得到不同标签。候选反向不能访问 clean chart，也不能以部分规约的字面标签固定所有已观察边，再在 27 类上局部输出。反例：{b['source']}。原生 SLICES 与 C2 均通过，SNF=(1,1,1)。仅观察第一对端点的一条边会被规约到零。完整图的两条平行边相差 (2,0,0)，{b['bounded_pairs']} 对有界表示中含该零标签的数目是 **0**。整数换基把这个差变成非零偶数向量，仍不能使零和另一个 [-1,1]³ 标签同时可用。已有边保持的定义必须是“已观察子图轨道保持”，允许重新规约其字面代表；同时还必须对多个代表与扩展轨道的质量正确归一化。

用已可见图构造规约不意味着重建未知的真实全图。如果可见图不连通，每个分量的绝对位移没有观测锚，新连接边使相对规约变化。候选算法可构造支持完整的分量连接、Gauge transport 与提议分层，但其候选数、重复质量与归一化还没有可扩展实现。单纯对全图套 D3PM+固定槽位 score 属于 D0/D1，不解决此反例。未用网络模块、真实采样或端点结果代替概率证明。
"""

projection=f"""## 终端整数图表投影

对固定晶胞基，要求每个 t_e+φ_u−φ_v∈[−1,1]³。每轴拆成 φ_u≤φ_v+1−t_e 与 φ_v≤φ_u+1+t_e，建立差分约束由 Bellman–Ford 求整数可行解。负环是该固定基下不可行证明。上界 O(3nm) 时间，O(n+m) 空间。{tiny['independent_cube_bruteforce']} 个有/无解的小三节点图用实际整势穷举独立验证。

{mt(["冻结面板","原始 native","默认重规约 native","C2","直接树规约在词表内"],[(a,c["original_native"],c["projected_native"],c["C2"],c["trivial_feature_bounded"]) for a,c in q["counts"].items()])}

304/304 能从树图表得到有界、同一轨道且 C2 合法的代表。主 Validation 中有 6 个原生终验由通过变拒绝。CPU 求解中位 {q['median_ms']:.3f} ms，P95 {q['p95_ms']:.3f} ms。原本可直接读出的原始代表不需要这一步。终端测试复用了原历史头部。整线、CIF、属性与开销仍未重新测定。

后验诊断只在这 6 项有改变的裁决上尝试允许的整数 representative，在每项最多 16 次范围内恢复 {u['recovered']}/{u['n']}，实际每项首次新候选通过。该设计使用部分图表和轴界，不传入原始边标签。它证明可行代表存在，未认证对新生成图的原生完备性。保留主失败和后验成功的不同统计身份。

## MAP 对概率

{p['projection_cases']} 个有限状态 score 例中，未投影的逐槽贪心 {p['greedy_valid']} 个合法，固定观测状态下穷举 MAP {p['projection_feasible']} 个合法，独立向量打分核对最优 gap=0，耗时中位 {p['median_projection_ms']:.3f} ms。另有硬观测切断顶点导致不可行的负控。约束是 toy 的覆盖与非零绕行，不是强制原数据满秩。CP-SAT/大图最优性和真实 logits 开销为 NOT_RUN。

若条件终态概率是 h(z)，精确逐步条件化需按 h(x_(t−1))/h(x_t) 对基础反向重加权。有限真值下 h-transform 恢复到直接终端条件分布，最大 TV {max(x['final_conditioned_TV'] for x in metrics):.2e}。仅逐步删不可完成前驱再归一化产生 TV {tvr[0]:.3f}–{tvr[1]:.3f}，取终端 MAP 的 TV 为 {tvm[0]:.3f}–{tvm[1]:.3f}。普通投影使硬约束可见通过并不等价于分布正确。大规模投影的端到端成本没有测量。
"""

resource_plan="""P159-S 的 953 个计时 worker 作业总重建约 3,108 个 CPU worker 秒，均值约 3.26 秒/作业。历史 960 请求的 16 worker 隔离批重建阶段合计 634 秒。若按 64–128 组成、K8、七个独立候选臂，上限 3,584–7,168 请求。按旧均速约 3.25–6.49 CPU worker·h；按旧冷批重建墙钟线性外推约 39–79 分钟。两者都未含新候选结构的时间分布变化、I/O、质量与代理。B0/B1 实际同候选时复用生成端，在两组读出中登记共享身份。

未来只有在认证真实模型支撑、前向反向归一化和同一周期约束表后才放行。等曝光、参数量、更新步骤。D0/D1/D2–D6 见交付表，先匹配模型的纯 图标签与 Gauge 核；投影消融共享底层权重。正式三 Seed 前先测独立等组成组从模型评估到 P96/D4 的完整耗时。固定 K8/R3，分别按等候选数、等 FLOPs、等端到端时长比较。合理 CIF 和唯一率非劣 −2pp，同组成多样性相对 −5%，采用代理另锁联合命中指标。64–128 只是发现规模，按组成级聚类预先估计方差及功效。P177 18 GPU·h、P178 6 GPU·h，24 总上限。新旧队列和目标不混合。"""

answers=[
 "冻结真实 24,324 条无损通过，源端与后端两层有符号边定义明确。",
 f"{g['gauge_trials']} 次整数 Gauge 的几何/环路检查通过，学习头等变性未测。",
 "同一有向环路的整数增益保留，换树保持绕行子格。",
 "秩 0–3 均保留；8/62/784/23,470，不把环个数当周期秩。",
 "保留每条位移不同的平行边，原生与 E2 自镜像边读出规则分别核对。",
 "原生单关系 DiGress 不足以表示；多通道适配可表示固定图表，质量充分性未实测。",
 "有限轨道正向无选规偏差。动态真实反向模型的独立收益未知。",
 "小图硬约束和候选读出有正向证据，默认真实投影会改变原生裁决。实际结构收益未测。",
 f"整数投影 CPU 中位 {q['median_ms']:.3f} ms，真实模型逐步投影和整线未测。",
 "304 条已存图可在 CPU 上回到合法格式。新模型生成率未测。",
 "304/304 通过 C2 回放。原生默认读取有六个额外拒绝，已做带标签的补救诊断。",
 "NOT_RUN，本轮无新 CIF 重建。",
 "NOT_RUN，不能根据有多少 toy 合法图判断材料多样性。",
 "小图逐步硬筛与 MAP 的终态质量和条件分布不同；真实产物分布未测试。",
 "NOT_RUN，没有等 FLOPs 对比。",
 "NOT_RUN，没有等时间端到端产出。",
 "只有可写的数学问题、数据和反例。独立生成机制及系统收益未证实。",
 "停止在 P176。修复反向支持与试验协议之前，不申请三 Seed。",
]
