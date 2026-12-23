"""Write decision, resource ledger, guardrails and next-round registry."""
from summarize import *

status=Counter(r["verdict"] for r in results)
s_text="、".join(f"{n} {v}" for v,n in status.items())
dd = {
 6:("P259 同 CDF Torch 与原生 multinomial","96 条留出候选划入三组，批规模可复用","直接 GPU 的分组 kernel 与概率","主吞吐不足，保留原型"),
 14:("P259 优化 C++ scalar vs AVX2","96 条留出请求、12 个目标","全等合法集合，热路径收益","桥接与整条运行链未证"),
 12:("原生缓存从头重放/全量/间隔恢复","Discovery 等 18 目标","6 个继续位置逐位且 RNG 完整","CPU 工程功能通过"),
 18:("Pymatgen FP64 与 GPU 27 镜像","3 工作负载 108 CIF","实际 GPU 单对数值，无 CIF 重建","整体开销上升，停止"),
 17:("同一历史服务、共享 FIFO","3 工作负载，每个 8 排序种子","模拟完成队列，无 live 进程池","优势与测量噪声接近"),
}
top=[]
for n,t in dd.items():
    a=results[n-1]
    top.append(dict(id=a["id"],activity=a["method"],strong=t[0],unit=t[1],verified=t[2],result=t[3],
                    effect=a["effect"],uncertainty=a["uncertainty"],verdict=a["verdict"]))
write(F/"P313_Top5_Comparison.csv",top)
conf=[
 dict(id="J06",data="P259 留出 96 请求，3 个 offset panel，9 种 workload-shape",
      comparison="同语义无排序 Dense CDF；常规 Torch multinomial",
      repeats="各 shape 11 计时轮，按规模及 offset 配对",
      verified="同随机数 token、误差界、实际 H20 timing；TTL 及完整 CIF/min 未测",
      evidence="independent/J06_optimized_gpu.csv",status="CONDITIONAL GO 工程"),
 dict(id="J14",data=f"P259 96 请求、12 目标、{kh} 状态（与本轮开发条件不交）",
      comparison="优化 C++ scalar",
      repeats="每目标 13 成对轮，置信区间按目标",
      verified="冻结相位位集合等价；父应用未改，系统端到端未复验",
      evidence="independent/input_receipt.json; independent/simd_*.csv",status="CONDITIONAL GO 工程"),
 dict(id="J12",data="三个已知真实归档 workload，共 18 目标",
      comparison="完整 KV 恢复、定间隔恢复、BOS 恢复",repeats="6 个继续位置",
      verified="CPU 同 logits、支持、采样和 RNG；不构成新数据确认",
      evidence="../P304_J12/live_restore_cpu.csv",status="仅工程"),
 dict(id="J17/J18/J19",data="原注册工作负载，无新增生成",
      comparison="共享 FIFO / 晶格 FP64参考和较快 GPU 近邻 / FP64直接求解",
      repeats="逐项原表；holdout 未开启",verified="候选未通过各自强对照增量或完整系统证据",
      evidence="../P309_J17/pilot.csv; ../P310_J18/gpu.csv; ../P311_J19/pilot.csv",status="未继续正式确认"),
]
write(F/"P313_Independent_Confirmation.csv",conf)
quality=[
 ("I07","GPU 逐输入 FP32 最大绝对误差 / TV / 固定样本","PASS",f"误差 {max_abs:.3g}、TV 最大 {max(num(i07guard,'tv')):.3g}、样本差 0"),
 ("J01","合法集预测质量 / 全深度","FAIL",f"跳支路整体合法 Top1 {pct(j1top)}"),
 ("J02","合法排序误差证书","PASS_NUMERICAL","证书仅覆盖部分量化样本，回退成本未测"),
 ("J03–J04","KV 扰动保真","FAIL_FOR_AGGRESSIVE","2bit 与大量淘汰导致排名和分布变化"),
 ("J05","逐 Token 保持目标模型 Greedy","PASS_PREFIX_ONLY","合法前缀验证成功，覆盖 4 步，训练型基线及采样未复现"),
 ("J06","3 输入精度的实机 FP32 计算合同","PASS",f"前置 cast 量化。{len(j6gpu)} 条计时，概率最大误差 {max(num(j6gpu,'max_abs')):.3g}、选择差 0"),
 ("J07","TopK 原词 ID tie / exact","PASS_CPU","1282 行，GPU Radix 原方案未实现"),
 ("J08","随机计数换 batch 顺序","PASS_COMPONENT","Philox uint32 对齐；未整合常驻 C2 调度"),
 ("J09","空行、越界、安全捕获","PASS_COMPONENT","只 bound 写入，PolyGraph 重叠"),
 ("J10","ragged 等价","PASS_COMPONENT",f"真实 Q/K/V 输出最大差 {max(num(j10g,'max_abs')):.3g}"),
 ("J11–J13","同条件复用、复放和恢复","PASS_COMPONENT","COW 仅内存模型；J12 KV/状态/RNG 真实；J13 人工故障"),
 ("J14/J15","真实 Token 级位支持/终止位置","PASS_MASK_ONLY",f"真实 {kh} 个 ABI 状态，完整 EOS 原生验证留原调用"),
 ("J16","周期边、反向边、同端多重边、自镜像","PASS_GRAPH_ONLY","独立线性集匹配，未证完整 CIF/规约不变"),
 ("J17/J20","没有删拒困难请求","PASS_SIMULATION","固定保留任务，真实在线峰值 P99 未测"),
 ("J18","与独立高精度周期距离","PASS_SINGLE_PAIR",f"最大 {rig18:.3g} Å；完整 P96 几何、公差和原生结构等价未测"),
 ("J19","残差证书与参考一致","PASS_SUBPROBLEM",f"{tally(j19r,'passes')}/{len(j19r)} 放行，其余回退"),
 ("全部候选","合理唯一 CIF、双属性和结构多样性","NOT_RUN","固定前缀/历史轨迹与已存 CIF。无新端点、无训练、无 C2 修改"),
]
write(F/"P313_Quality_Guardrails.csv",[
    dict(id=i,guard=g,status=s,result=r) for i,g,s,r in quality])

cpu_cost=[]
for p in sorted((ROOT/"logs").glob("*.resources.txt")):
    data=p.read_text()
    if not data:continue
    pattern=r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\): ([\d:.]+)"
    part=re.search(pattern,data)
    if not part:continue
    q=part.group(1).split(":")
    s=round(sum(float(x)*60**j for j,x in enumerate(reversed(q))),2)
    code=re.search(r"Exit status: (\d+)",data)
    cpu_cost.append(dict(task=p.stem.replace(".resources",""),wall=s,exit=code.group(1) if code else "",
                         evidence=link(p)))
write(F/"P313_Phase_Costs.csv",cpu_cost)
put(F/"P313_Compute_Cost_Summary.md",f"""
# 实际资源

历史 I07 单独持卡预算 0.5 GPU·h，实际保守上界 **{held_i:.6f} GPU·h**。新方向上限 12，本轮保守上界 **{held_j:.6f} GPU·h**。两者合计 **{held_i+held_j:.6f} GPU·h**。采用启动至退出计时，包含 CPU import 及 CUDA 建立之前耗时。GPU 任务预算分别登记，脚本墙钟上限每段 1400 s。真实用量不超过报告。独占监控每 2 s 采样，GPU 峰值实际以 torch allocator 和设备查询各自定义。

已记录工具阶段墙钟求和 {sum(r['wall'] for r in cpu_cost):.2f} 秒，包含并行与失败，不能作为本轮绝对历时。CPU 源码、离线编译、历史标签与 CUDA 任务不重复摊销。重建对照使用已存 CIF/服务。没有新训练或新端到端生成。

{md([dict(stage=k,**v) for k,v in ledger.items()],[("stage","GPU 任务"),("launch_to_exit_upper_s","墙钟保守 s"),("gpu_h_upper","GPU·h 上界"),("exit","退出码")])}

{md(cpu_cost,[("task","CPU/运行阶段"),("wall","分段墙钟 s"),("exit","退出码"),("evidence","证据")])}

### 失败留痕

- CPU fixture 首次访问错误模块名 blocks，随后重试遇到前次遗留输出，再次修正挂钩到每个分支的 Block 元素。初次及后续日志和该阶段写出的只读快照分别保留，最终 1,282 读出完整。
- CUDA 首次离线编译缺数学常量头，保留日志。补头文件后在本地编出 sm_90。
- {trit_text} 保留两次 SSH kex 关闭的原记录。
- 历史文件、P195 checkpoint、C2、P96、ALIGNN 与 D4 无修改。P146 Final 160 未接触。

[CPU 初次挂钩](../logs/fixtures_first.log) · [导出碰撞](../logs/fixtures_collision.log) · [容器挂钩](../logs/fixtures_sequential_hook.log) · [CUDA 首次编译](../logs/new_cuda_build_first.log) · [SSH 初次](../logs/triton_ssh_first.log) · [SSH 第二次](../logs/triton_ssh_second.log)。
""")
claims=[
 ("历史 I07 真实 GPU 变快","已直接核查","P290 I07 独立收据与 H20 数值守卫","CPU 与 GPU 间都能说明 head，整条系统增益上界小"),
 ("J06 算子收益","已直接核查","J06 主体和独立 P259，同概率/固定 uniform","Amdahl 按采样段估算，未证明全流程"),
 ("J14 C2 位集合一致","已直接核查","旧 ABI 与独立 P259 状态","关键热循环，在 EOS 原生 graph/CIF 入口之前"),
 ("J12 完全恢复","已直接核查","真实 CPU SlotKV 表的 18 个中断","同进程载入字节；同模型、dtype、CPU；不含跨设备"),
 ("J17/J20 系统吞吐","由数据推断","实际工作服务时长的离线重放","真实在线吞吐未核查"),
 ("J09 新的 Plan Buffer 机制","已直接核查","PolyGraph §3 与样例 kernel","机制重复，工程产物保留"),
 ("第二创新点","由数据推断","I07 历史回补之外的 20 项和确认表","本批未达到独立算法和实际系统收益交集"),
 ("CIF 质量/属性提升","未核查","未新增产生端点","不使用同精度 readout 代替端点证据"),
]
put(F/"P313_Claim_Evidence_Matrix.md","# 声明与证据\n\n"+md(
    [dict(claim=c,level=l,source=s,limit=t) for c,l,s,t in claims],
    [("claim","声明"),("level","证据等级"),("source","证据定位"),("limit","适用范围")])+
    "\n\n[数值护栏](P313_Quality_Guardrails.csv) · [独立复核](P313_Independent_Confirmation.csv)。")
put(F/"P313_Second_Contribution_Ranking.md",f"""
# 第二创新点排序

1. 论文第二创新点。空缺。两项正向微基准都没有证明强方法之上的端到端科研收益。
2. 独立备选。暂空。J06 的 C2 mask 采样有实机算子增量，J14 的 CPU 部件在独立归档上复现。I07 属历史回补。J12 至少证明了固定环境的精确恢复边界。
3. 下批优先。把计算预算转向 CIF 重建的真实临界路径和失败恢复。优先定位 P96 某类确定可复用的数值求解或状态修复，随后验证能否在同输出下减少实测响应时间。J17/J20 的优势须在既有共享 FIFO 和异步流水之上直接验证。

不建议把 J06、J14 或 J09 改名成独立算法。J06 的原生采样时间占缓存解码与采样合计约 {pct(ceil6)}。J14 已超过热路径 30% 线，但计时不含 C2 全接口、状态追加和原生验收，原创性风险也未解除。J09 已有 PolyGraph 对应机制。
""")
put(F/"P313_Thesis_Recommendation.md","""
# 论文建议

第一创新点使用 C2 动态周期拓扑约束解码。D4 写成质量约束候选选择和多样性维护的系统模块。第二创新点暂空。J06/J14 可作为部署性能附录，J12/J13 可作为确定性恢复和证据可追溯的工程章节。I07 的历史新增 GPU 证据收进其自身档案，保留本轮引用。

新贡献依次检查独立机制、最强公平对照、同输出的实用收益、与 C2 的同主题解释、独立复验和可写性。当前最值得研究的是 P96 的真实高成本阶段，而不是继续追逐词表算子微小份额。扩大前先取得分项真计时、冻结强基线和跨目标验证。
""")
put(F/"P313_GO_STOP_Decision.md",f"""
# SECOND_CONTRIBUTION_NOT_FOUND

20 个新增方向均完成最低先导。裁决是 {s_text}。CONDITIONAL GO 仅允许将 J06、J14 作为后续工程/瓶颈补证，尚没有论文第二创新点。I07 补完真实 H20，另记成本。其它五个 P290 GPU 待测方向保留原判定。

1. 独立机制。J14 的周期端点下界可向量化，J06 的低成本 mask/概率执行可拆分，皆有经典技术前驱。J09 为 PolyGraph 机制重复。
2. 最强对照。J06 对无排序 Torch 的算子收益已实测。{trit_text} J14 对冻结优化 scalar 可复现，原生应用完整路径证据未完成。
3. 实际收益。观察到算子加速和 CPU 恢复，未确认 P96、ALIGNN、D4 合并的有意义增量。
4. 主题一致。所有方向以冻结 C2 结构化生成系统为底，论文第一创新点不变。
5. 论文适配。工程附录和可靠性分析可撰写，第二独立算法需额外证据。
6. 独立确认。J06、J14 使用本批留出的归档 P259，首次外部端点和各类整系统确认均未运行。
7. 下一批。排除普通早退、短窗 KV 压缩、通用 Plan Buffer、仅替换随机流、标准 SIMD 和仅模拟队列。优先可测真瓶颈与结构正确性问题。

[20 项比较](P313_20_Directions_Comparison.csv) · [配对差](P313_Paired_Effects.csv) · [独立确认](P313_Independent_Confirmation.csv)。
""")

next_round=[
 ("K01","周期树宽的精确消元","把 P96 forest 方程重新排列为小 separator 的局部消元","冻结 dense 与稀疏 LU","保持严格几何且求解层至少减少 30%，整段占比够大","区分 J19 精度与本项消元结构"),
 ("K02","矩阵局部移位的低秩更新","对有共同定序前缀的合法图可证明地更新 Cholesky 或 LU 前因子","P96 完整重建；同尺寸符号排序缓存","有重用且首次变化后所有端点一致","J16 只做 parser，本项要求可验证算子更新"),
 ("K03","拓扑分隔器并行重建","用可证 coupling 的块 Schur 补并行建立周期分量，而非分别优化后拼接","P96 同分量解和通用稀疏分解","严谨配对且已有工作区分度","不再做完整多重边表示压缩"),
 ("K04","优化器的周期同构 warm start 合同","基于 exact E2 和合法几何胞基变换复用初始化，证明右端/初值对应","每候选原生 P96，普通 exact duplicate cache","节省实机优化迭代且质量匹配","禁止复用同拓扑的最终几何和标签"),
 ("K05","CIF 重建缓存的接受与陈旧失效","以模型/版本/输入/公差的可证明等价键复用已完全认证的端点","内容哈希和当前缓存","真实线上高命中且结果无错接","区别 I14 mask 状态复用"),
 ("K06","周期几何求解的稀疏模式自检","用不依赖浮点的结构秩证书防止不可解矩阵进入数值优化","P96 秩判据；P173 既有 HNF","失败能提前裁决且合理 CIF 假拒 0","不重新做 I01 前缀可达性"),
 ("K07","求解器异常的微分定位","用 P96 的随机扰动和变量重参数化定位哪个阶段破坏等价，输出最小反例","固定几何回放、P96 可重复日志","找到真实新缺陷并配对修复","区别只注入的 I18/J13"),
 ("K08","结构重建 Solver 预算预测器","以周期残差梯度范数预测同一优化作业的完成时间，比较早期观测的物理信号","FIFO 与 elapsed threshold","无提前删请求前提下有现实吞吐","区别生成预算分配 I16"),
 ("K09","高成本 MLIP 证人延用","仅对可认证的等价表示重用模型前向几何图，物理端点照旧计算","模型自己的 neighbor cache","带缓存建构成本仍过端到端门","不做代理筛选 J20"),
 ("K10","周期最小像的候选向量枚举","复用约化晶格的球面枚举结构，按 cell 而非 pair 并行","ASE Minkowski 与 Pymatgen 向量化库","复杂斜胞准确，真实成批 P96 提速","J18 是全枚举逐 pair 原型"),
 ("K11","可核查结构标准化日志","记录规范化操作群的可逆证书，统一 CIF 与重复判定语义","原 E3 matcher、只存 CIF","减少不能解释的合法重复判定","有歧义的匹配不跳过"),
 ("K12","确定性阶段预算分账","在相同 EOS 轨迹上拆分 GPU/CPU/GPU 等待与实时占用，验证不同任务阶段公平性","静态流水成本模型及原资源台账","真实端到端公平/吞吐至少一项改善","区别 J20 固定背压"),
 ("K13","原生跨模型条件映射校验","用显式属性条件随访保持 logits/proxy 版本一致性，在推理入口严格验证","当前 SHA 与 manifest；普通请求校验","真实回归错误可复现","无真实故障即工程"),
 ("K14","尺度不变的生成结构哈希 gate","对基矢变换和周期标签变换间的等价类做候选检索加严格复核","P10 E1/E2/E3 与已有 matcher","减少复核调用且保证召回","必须明显超过 P10 本地规模"),
 ("K15","周期序列后缀的对齐学习目标审计","区分真实动态合法集合下 TP 变化与裸 token 全词表误差，精确归因校准差","P19 合法端点损失、P55、P99","证明新校准信号并超强 baseline","没有新信号时只做分析"),
 ("K16","后端非确定性的异步合并修复","多个阶段以固定可复现提交顺序记录 equivalent duplicates，评估失败恢复","普通幂等任务表、J12 CPU KV","并发和故障下成功率更高","不重复实现 prefix checkpoint"),
 ("K17","面向处理延迟的可组合不变量","推导给定 window 边界的最大状态数与可解释 sync bound，用真实 trace 证伪","当前原生 mask profile，现有 Amdahl","减少不可观测系统成本","仅估算不做创新"),
 ("K18","周期约束中间表示的差分编译验证","建立规格到 C2 编译目标间的语义对齐证明，覆盖多动态字段闭环","P173 F03/F04 和普通 grammar 编译","证明独立新增不变量且真错误可诊断","区别 J15 热相位模板"),
 ("K19","可独立审计的成对系统试验","在真实端到端包括共享 CPU 后端时按负载簇配对预算，逐项证伪伪加速","冻结普通 FIFO、多随机重复","估计效率提高且对漂移稳健","仅定测试协议不占第二创新"),
 ("K20","跨后端自适应结构表示密度","由真实缓存和符号解码代价选择可逆 ABI 蒸馏表示，不换原生输出","原 C2 标签与 P159 PEAR","保持端点分布且 P96 数据搬运下降","区别 I09 单纯 mask 压缩"),
]
write(F/"P313_Next_20_Directions_Registry.csv",[
    dict(id=i,method=p,hypothesis=h,baseline=b,go=t,overlap_guard=s,status="PROPOSED_NOT_RUN")
    for i,p,h,b,t,s in next_round])
put(F/"P313_README.md",f"""
# P291–P313 第二批 20 项探索

**SECOND_CONTRIBUTION_NOT_FOUND。** {s_text}。C2 第一创新点，D4 系统模块。P290 的历史 I07 独立回补完成，五个旧待测方向保持状态。

- I07 H20 微基准，Dense→合法行 gather→融合 {i07s['dense']:.2f}→{i07s['gather']:.2f}→{i07s['fused']:.2f} μs。输出头约占冻结 decode {pct(ceil7)}。
- J06 在留出工作负载上，同序无 TopK/TopP 的 Dense CDF {j6n('dense_id_cdf'):.2f}→{j6n('cuda_legal_cdf'):.2f} μs。{t6note} 未确认端到端质量或吞吐。
- J14 按目标配对得到 AVX2 合法 mask 降时 {note_ci(j14)}。12 个 P259 目标 {kh} 步零 mask 分歧，原生前缀和 CIF 流水仍未联调。
- J12 真实单节点 CPU 复放逐位通过；固定间隔 KV 恢复 {r12('interval_kv'):.2f} ms，完整恢复 {r12('full_kv'):.2f} ms。
- compute-2 GPU 2，历史 I07 保守 {held_i:.6f} GPU·h，本轮 {held_j:.6f} GPU·h。全部新端点、训练和 DFT 计数均为 0。

| 交付 | 文件 |
| --- | --- |
| 决策 | [GO/STOP](P313_GO_STOP_Decision.md) · [第二创新点排序](P313_Second_Contribution_Ranking.md) · [论文建议](P313_Thesis_Recommendation.md) · [声明矩阵](P313_Claim_Evidence_Matrix.md) |
| 20 项结果 | [CSV 总表](P313_20_Directions_Comparison.csv) · [报告](P313_20_Directions_Results.md) · [Transformer/KV](P313_Model_Inference_Results.csv) · [GPU](P313_GPU_Kernel_Results.csv) · [Runtime](P313_Runtime_Results.csv) · [重建](P313_CIF_Reconstruction_Results.csv) |
| 历史与系统 | [I07 及待测项](P313_P290_Backlog_Status.md) · [基线 Profile](P313_System_Profile.md) · [成本](P313_Compute_Cost_Summary.md) |
| 查新 | [参考论文、源码](P313_Literature_Audit.md) · [重叠核对](P313_Algorithm_Novelty_Audit.md) |
| 统计与质量 | [Top5](P313_Top5_Comparison.csv) · [留出复验](P313_Independent_Confirmation.csv) · [配对区间](P313_Paired_Effects.csv) · [护栏](P313_Quality_Guardrails.csv) |
| 复现 | [初始合同](../manifests/prereg.md) · [确认合同](../manifests/confirmation.md) · [SHA256SUMS](SHA256SUMS) |
| 后续设计 | [第三批候选登记](P313_Next_20_Directions_Registry.csv) |

历史轨迹、实机算子、新端点和生产端到端的证据分别记录。所有 P0–P290 内容保留，P146 Final 未解封。
""")
put(ROOT/"README.md","""# P291–P313

[报告首页](P313_final_report/P313_README.md) · [20 项总表](P313_final_report/P313_20_Directions_Comparison.csv) · [最终裁决](P313_final_report/P313_GO_STOP_Decision.md) · [SHA256](P313_final_report/SHA256SUMS)。
""")
print("P313",dict(status),"historical_i07",held_i,"new_gpu",held_j)
