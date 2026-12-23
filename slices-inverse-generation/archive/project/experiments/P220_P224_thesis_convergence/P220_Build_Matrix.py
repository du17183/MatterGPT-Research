"""Build the thesis evidence register from verified, canonical paths."""
from P220_Recompute import R,E,MG,MF,REL,I1,I2,RC,read,verify,csv_out,put,SOURCE

fx=I1/"results"
fcode=I1/"method/confirmatory_sampler.py"
rbase=I2/"results/mattersim_late_force_guidance_formal256"
rcode=I2/"method/late_force_sampler.py"
second=MG/"research/alignn_stage2b_retry_20261116"
reroll=MG/"research/fixed_k2_vs_reroll_20261111"
p115=E/"P115_c2_d4_integrated_validation"
p116=E/"P116_independent_target_generalization"
p117=E/"P117_independent_physical_quality"
c2=E/"P30_constrained_curriculum/src/mask30.py"
d4=E/"P111_diversity_preserving_generation/src/select111.py"
p197=E/"P195_P199_property_conditioned_diffusion"
p200=E/"P200_P205_downstream_aware_composition_generation"
p210=E/"P206_P210_downstream_distribution_guidance"
p218=E/"P216_P220_ar_fixed_k2"
audit=read(R/"P220_Recomputed_Evidence.json")
ident=audit["identity"]
MG_SHA=ident["mattergen"]
AR_SHA=ident["p195_ar"]
C2_SHA=";".join(ident["mattergpt"])
D3_SHA=";".join([AR_SHA,*ident["p195_d3"]])
records=[]


def add(id,algorithm,claim,report,code,sha,exp,base,size,train,effect,ci,trade,cost,level,use):
    verify(report)
    verify(code)
    records.append(dict(Claim_ID=id,Algorithm=algorithm,Claim=claim,Source_Report=str(report),Source_Code=str(code),
             Checkpoint_SHA256=sha,Experiment_ID=exp,Baseline=base,Sample_Size=size,Training_Seeds=train,
             Effect_Size=effect,Confidence_Interval=ci,Quality_Tradeoff=trade,Compute_Cost=cost,
             Evidence_Level=level,Thesis_Eligibility=use))

add("F01","Fixed-K2","固定脉冲分支和SAFE-A在CHGNet代理上改善C0",fx/"c1_historical_final_report.md",fcode,MG_SHA,
    "C1-128 t=0.1","同seed CFG=2 C0","1标量目标；128推理种子对；部署每K2种子3端点及C0共享",
    "1冻结公开权重；公开训练seed身份未核查","0.03479644→0.02633236；24.32%；W/T/L 53/75/0",
    "绝对改善[0.00581652,0.01139099]","Novel 71.09%→65.63%；E-hull 0.10430→0.08113；Stable 58.59%→70.31%；NUS 32.81%→37.50%；validity 100%",
    "4400 vs 2000逻辑score；3 vs 1两代理终点评估；11200历史采集score/seed","B","主章；只对C0")
add("F02","Fixed-K2","第二磁性代理保留相对C0优势",second/"README.md",second/"retry_launcher.py",MG_SHA,
    "ALIGNN-P1 C1-128复评","同端点C0","128推理seed配对；整项398唯一CIF；P1无失败",
    "同F01", "0.056587→0.048211；14.80%", "绝对改善[0.004422,0.012612]；相对[8.10%,21.61%]",
    "另一代理；训练数据可能重叠；定义与DFT未闭合", "398 CPU推理；另32回归；0 GPU·h", "B","主章支持性复评")
add("F03","Fixed-K2","在不同Search128上未建立相对独立重抽优效",reroll/"full_report.md", MF/"experiments/trajectory_search/analyze.py",MG_SHA,
    "search_baseline128 + ALIGNN-P3","同一C0加一次独立完整C0；同SAFE-A","另128推理seed对；K2三候选vs独立两候选","同F01",
    "K2−重抽CHGNet MAE +0.00140966；ALIGNN重抽−K2 -0.001513",
    "CHGNet[-0.00214580,0.00499219]；ALIGNN[-0.006051,0.002824]",
    "不同候选数；既不能判优也不能判等价","4400 vs 4000 score；分别3与2个端点评估","D","局限；同预算优效禁用")
add("F04","Fixed-K2","共同随机数、前缀状态与C0回退可精确审计",fx/"c1_historical_final_report.md",fcode,MG_SHA,
    "C1 Branch capture","完整独立C0复现","128推理种子；全部有C0重放","同F01","75/128回退；CP400克隆；两个后缀",
    "代码性质及计数","护栏仅针对已编码代理字段；Novel/MaxF/RMSD未被选择约束",
    "部署4400 score；原始采集11200 score","B","方法与工程护栏；无回退净效应")
add("R01","RC-NFGD","晚期位置预测器反馈下降MatterSim预弛豫MaxF",rbase/"final_report.md",rcode,MG_SHA,
    "Formal256 t=0.2","同seed固定CFG 2 C0","1标量目标；256推理配对、512结构","1冻结公开权重；训练seed身份未核查",
    "0.22640837→0.15891149 eV/Å；29.81%；254/0/2",
    "绝对改善[0.046627,0.105057] eV/Å；相对[21.42%,40.88%]",
    "MatterSim同源；Property MAE +1.14%；Stable/Validity 80.86%/100%不变；NUS+0.39pp","各2000 score；F0 20力调用；92.85/92.66 s/样本历史端到端生成", "B","主章；同源代理效应")
add("R02","RC-NFGD","CHGNet预测力下方向复现",I2/"README.md",I2/"method/independent_mlip.py",MG_SHA,
    "Formal256双势复评","相同C0结构","原256推理seed配对；512结构","同R01",
    "0.19389064→0.16605730 eV/Å；14.36%；172/0/84","绝对改善[0.007052,0.064868] eV/Å",
    "另一势未参与在线力反馈；可能训练数据重叠；不是额外seed或DFT",
    "512已有结构复评；与主采样成本分报","B","主章；跨势方向证据")
ab=I2/"results/ablations"
add("R03","RC-NFGD","在线与等力调用POST在终态力上的边界",ab/"mattersim_equal_budget_post_generation/final_report.md",
    I2/"method/experimental_sampler.py",MG_SHA,"A6-32","原C0+采样后20力修正","32推理seed配对；三臂",
    "同R01","MatterSim MaxF C0 .214179，F0 .163650，POST .043275 eV/Å",
    "配对来源见报告；不套用Formal256区间","同源；POST终态MaxF更低","各2000 score；F0/POST均20力调用；历史85.38 s均值","B","必须报告负对照")
add("R04","RC-NFGD","方向有支持，位移上限作为保护而非收益必要条件",
    ab/"mattersim_force_direction_ablation/final_report.md",I2/"method/experimental_sampler.py",MG_SHA,
    "A3-32 / A4-32","无力、错配方向及另队列去饱和与hard-cap","各32推理seed对；方向5臂/有界3臂；独立队列",
    "同R01","G1 .098500 < G0 .141690；有界T1 .231502 > 无饱和T2 .060834，eV/Å",
    "各配对区间见消融报告","G4反转配对F0方向；A4未证明门必要","每有力 arm 20力调用","C","机制支持及反例；不作独立优效")
add("R05","RC-NFGD","已有真实累计窗口消融，未识别纯时机",MF/"docs/rcnfgd_timing_analysis_final.md",
    RC/"rcnfgd_timing_ablation_20260929/generate_timing_seed.py",MG_SHA,"Timing-32","C0 / Early / Middle / Late",
    "32推理种子×4臂=128","同R01","MaxF .189865/.168597/.140718/.138639；Late改善在32/32方向为正",
    "Late−C0 [-0.068340,-0.037698]；对Early/Middle区间跨0",
    "开始时点与累计力调用共变","实测平均力调用0/931.5/500/20；生成86.7/258.5/106.5/88.3s","B","机制局限；不可称晚期最优")
add("C01","C2","固定组成合理CIF收益复现",p116/"reports/P116_GO_STOP_Decision.md",c2,C2_SHA,
    "P115-104 / P116外部128","同权重C0无C2；候选未择优","P115:104目标×3×8=2496/臂；P116:128×3×8=3072/臂",
    "3独立训练seed 9301/9302/9303；两队列复用","P115 +16.59pp；P116 2130/3072→2765/3072 +20.67pp",
    "按目标 P115[12.30,21.23]pp；P116[16.93,24.61]pp",
    "P116未见组成子层 +16.86pp；固定已知组成和词表；物理后端成功不是DFT",
    "P115新增0.091079 GPU·h；P116全阶段0.245606 GPU·h；成本跨宿主不可宣称提速",
    "A","可作算法主章；A路线附录")
add("C02","C2","局部遮罩效应与整套策略效应可区分",
    E/"P118_ablation_complexity/P118_C2_Ablation_Audit.md",c2,C2_SHA,
    "P16 / P118","C0/C1/N1/N2/C2/C3","每臂300请求；P16权重不是P116权重",
    "P16:3独立模型权重；具体SHA不沿用P116","EOS +14.3pp；节点上限 +3.0pp；N2−N1 +15.3pp；C2−N2 +29.3pp",
    "逐项见P16历史区间","N2含终止+预算+尾PAD，不能分离纯预算；C2−N2不只动态端点",
    "C3历史GPU 230.39s vs C2 173.29s","C","整策略与可识别组件；勿分配纯净因果")
records[-1]["Checkpoint_SHA256"]="P16 identities distinct from P115/P116; see P16 audit"
add("D01","D4","同一C2候选池的结构分散度与唯一性提高",p116/"reports/P116_Generalization_Results.md",d4,C2_SHA,
    "P115 / P116","同池D2质量排序；K=8 R=3","P116:128目标×3权重；1152槽/臂；同3072候选池",
    "3独立权重复用同C2比较", "指纹 0.09677→0.14767；唯一有效93.06%→98.00%；合格结构质量口径单列",
    "距离Δ+0.05090[0.04230,0.06000]","联合代理命中92.45%→92.27%；几何多样性",
    "新增生成0；P0+P96共用，MaxMin CPU","A","选择疗效成立；系统模块")
add("D02","D4","抽样独立势物理非劣未闭合",p117/"P117_GO_STOP_Decision.md",d4,C2_SHA,
    "P117","同池D2","40个分层CIF；12同组成配对，6双收敛；DFT最高设置0对",
    "使用历史权重；此项不是新训练复制","6/6双收敛对子D4终态能更高；+0.0933 eV/atom",
    "描述性[0.04755,0.16146] eV/atom","D2/D4收敛9/12 vs 6/12；选择性分母",
    "DFT三任务、完整计时2.107 CPU·h；资源 BLOCKED","D","保留局限；不宣称物理质量提升")
add("D03","D3","双条件自由组成扩散探索有优势，新目标不确认",p200/"P205_final_decision/P205_P197_Reproduction.md",p197/"src/generation.py",D3_SHA,
    "P197 / P200新目标","同条件MatterGPT+C2","16目标每臂128 RAW；复验32目标每臂256 RAW",
    "每生成流程一组冻结训练身份；非多训练seed","43.75%→57.03%；复验42.19%→45.31%",
    "[6.25,20.31]pp；新目标[-2.73,8.59]pp","ALIGNN双属性；初始化训练历史与组成/拓扑共同改变",
    "P195–199总0.14286、P200–205总0.08940 GPU·h；非等训练开销","C","生成强基线")
add("A01","AR-Fixed-K2","当前自回归迁移未达固定候选数强对照",p218/"P220_compute-2_GPU0_RESUME.md",p218/"src/pilot.py",AR_SHA,
    "P218 32发现目标","同C0＋独立Best-of-3","32目标；384候选请求；每策略32输出；16开发目标另计",
    "1冻结训练seed 19501","16/32 vs 23/32；测量组件回放18/32",
    "同候选数−21.875pp[−37.5,−9.375]；组件回放−6.25pp[−18.75,6.25]",
    "28/64偏移槽越支持界；22/32回退；ALIGNN同源",
    "两段0.046228 GPU·h；实际同墙钟NOT_RUN","D","本版关闭；保留原INCONCLUSIVE状态")
add("X01","GF-Diff","规约正确性及加速成立，整机未达到B1",E/"P180_P184_gauge_feasible_discrete_diffusion/P184_GO_STOP_Decision.md",
    E/"P180_P184_gauge_feasible_discrete_diffusion/src/codec184.py","not cross-walked","P184","B1冻结强对照",
    "每臂512请求","1", "B6−B1合理CIF −8.59pp","[−14.84,−2.54]pp","固定组成；护栏失败","见P184成本","D","STOP，算法诊断保留")
add("X02","PMD","多重边结构化去噪未同时满足实际收益与护栏",E/"P185_P189_periodic_multiedge_diffusion/P189_GO_STOP_Decision.md",
    E/"P185_P189_periodic_multiedge_diffusion/src/data189.py","not cross-walked","P189","冻结B1",
    "每臂512请求","1继续训练权重","结构表见P189","主要放行门不满足","固定预算及单训练seed","见P189成本","D","INCONCLUSIVE")
add("X03","NCD-Diff","有限覆盖修复Oracle不足以放行",E/"P190_P194_node_coverage_constrained_diffusion/P190_failure_attribution/P190_GO_STOP_Decision.md",
    E/"P190_P194_node_coverage_constrained_diffusion/src/oracle190.py","not cross-walked",
    "P190","B1基线失败集合","失败子队列；详见P190登记","冻结B1",
    "有限oracle重建筛查","不外推","预算修复与改变分布不同","P190 GPU 0","D","STOP，后续NOT_RUN")
add("X04","DCSG","组成重加权与前缀成功反馈未解锁",p200/"P205_final_decision/P205_GO_STOP_Decision.md",
    p200/"src/compose200.py",D3_SHA,"P202–P205","P200原生和因子对照","32目标；新训练NOT_RUN",
    "沿用父身份","组成+2.54pp，拓扑+0.59pp","[−3.71,8.79]；[−2.73,3.71] pp",
    "路径未确证","本轮0.08940 GPU·h","D","INCONCLUSIVE")
add("X05","DDCG","联合反馈没有证实增量",p210/"reports/P210_GO_STOP_Decision.md",
    p210/"src/guide208.py",D3_SHA,"P208–P210","同组成池原生截取G0","16发现目标×8请求/臂；独立确认未跑",
    "生成器复用；预测器训练另计","43.75% vs 41.41%，+2.34pp","[−3.91,8.59]pp","选择与连续NLL非同一目标",
    "0.02455 GPU·h整阶段","D","STOP正式增量")
add("X06","条件残差与分时属性","预测信号、时间步条件及rollout监督未获放行",p197/"reports/P199_GO_STOP_Decision.md",
    p197/"src/conditional.py",D3_SHA,"P198–199","同构成/同带配对",
    "147同组成对，864时间干预，真实末级兼容7/64","冻结模型；后续未训练",
    "DATA_BLOCKED/INCONCLUSIVE","时间多比较未过门","不能推广到所有后续方法","见P199成本","D","NOT_RUN formal")
csv_out("P220_All_Algorithms_Evidence_Audit.csv",records)
csv_out("P220_Evidence_Audit.csv",records)
put("P220_Claim_Source_SHA256.json",SOURCE)
print(len(records),"claims with source paths verified")
