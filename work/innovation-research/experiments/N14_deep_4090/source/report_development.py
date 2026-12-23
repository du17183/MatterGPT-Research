"""Document each experiment's results and scope of inference."""
from collections import Counter,defaultdict
import numpy as np
from report_utils import lab,read,js,save,put,pct,ci,effect,sel,val,md,time

b1=read("development/mechanisms/Paired_Results.csv")
learn=read("development/full_learning/Paired_Results.csv")
lock=js("confirmation/execution_lock.json")
best=lock.get("selected_fixed","deep_p2")
narm=lock.get("new_arm","deep_trf_slots")
cost=read("N14_Jacobian_Cost_Breakdown.csv")
branches=read("N14_Branch_Switch_Statistics.csv")
locals=read("development/True_Row_Column_Timing.csv")
coupling=read("development/N15_Coupling_Values.csv")
states=read("Counterfactual_State_Manifest.csv")
training=read("models/training_metrics.csv")
cla=read("development/Controller_Closed_Loop_Per_Composition.csv")
devices=read("models/inference_devices.csv")

pers=[r for r in branches if r["split"]=="D_dev" and r["arm"]=="p8"]
strat=[r for r in branches if r["split"]=="D_branch_pool" and r["arm"]=="p8"]
nchange=sum(r["any_switch"]=="True" for r in pers)
tries=sum(int(r["switch_attempts"]) for r in pers)
reject=sum(int(r["rejected_switch_steps"]) for r in pers)
after=sum(int(r["rejection_next_step"]) for r in pers)
affected=sum(int(r["affected_rows_total"]) for r in pers)
mechanism=js("development/Branch_Attribution_Diagnostics.json")
extra=""
if mechanism:
    cross=mechanism["cross"]
    stay=mechanism["stay"]
    extra=f"""额外的同状态重演显示，跨分支试探的拒绝率为 {cross['rejections']:.1%}，稳定试探为 {stay['rejections']:.1%}。这些观测受同轨迹内选择影响。已接受的切换行均属于未覆盖对截止分支。切换行解析差相对完整 Jacobian 范数的中位为 {mechanism['median_prior_relative_full']:.2g}，应用单步割线后为 {mechanism['median_secant_relative_full']:.2g}。按分支一律全量刷新缺少拒步比较和矩阵失效强度的支持。 [切换行类型](development/Accepted_Branch_Row_Transitions.csv) · [切换行误差](development/Branch_Row_Jacobian_Error.csv)"""
local_med={f:float(np.median([float(r["elapsed_s"]) for r in locals if r["split"]=="D_dev" and r["fraction"]==f]))
           for f in ("0.1","0.25","0.5","1.0","metric")}
j=[r for r in cost if r["split"]=="D_dev" and r["arm"]=="p8"]
total=sum(float(r["solver_s"]) for r in j)
linear=sum(float(r["linear_s"]) for r in j)/total
exact=sum(float(r["full_jacobian_s"]) for r in j)/total
save("N14_Performance_Bottleneck_Report.md",f"""
# N14 逐迭代与瓶颈

D_dev 的固定周期 8 对照中，{nchange}/{len(pers)} 个独立组成实际出现分支签名改变，共 {tries} 次试探变化、{affected} 次残差行变化。其中 {reject} 次切换试探步被拒收，{after} 次切换后的下一步被拒收。较大结构组成的 D_branch_pool 中有 {sum(r['any_switch']=='True' for r in strat)}/{len(strat)} 个发生历史状态切换。仅从这个池提取机制富集组，不用于总体外推。分支统计不等同于独立排斥对样本数，跨同一截止反复试探会重复计数。

固定周期 8 的轻观测中，解析全 Jacobian 与线性子问题分别占 Stage 2 {exact:.1%} 和 {linear:.1%}。冻结 B3 的详细 FG 请求保留哈希，无法恢复的中间向量字段留空。原始 Stage 1、GFN-FF、Stage 2、NequIP、CIF 读回单列；旧后处理的 CIF 写出与几何检查共享区间。详细事件追踪与轻观测和实际 P96 计时分开。

共享已求出的残差帧以后，构造 10%、25%、50% 行的中位用时为 {local_med['0.1']*1e6:.1f}、{local_med['0.25']*1e6:.1f}、{local_med['0.5']*1e6:.1f} µs，完整为 {local_med['1.0']*1e6:.1f} µs。局部路径确实省去指定行之外的导数乘积，弧向量和完整残差帧仍然要算。完整 P96 闭环没有证据可用母算子的降时比例直接外推。

{extra}

[逐迭代记录](N14_Iteration_Trace.csv) · [分支统计](N14_Branch_Switch_Statistics.csv) · [真实成本](N14_Jacobian_Cost_Breakdown.csv) · [局部计时](development/True_Row_Column_Timing.csv)
""")
save("N15_Block_Coupling_Analysis.md",f"""
# 晶格与余循环块耦合

本机测量 {len(coupling)} 个线性化点。晶格度量维数 {min(int(r['metric_columns']) for r in coupling)}–{max(int(r['metric_columns']) for r in coupling)}，余循环维数 {min(int(r['cocycle_columns']) for r in coupling)}–{max(int(r['cocycle_columns']) for r in coupling)}。以 ||H_mc||_F / sqrt(||H_mm||_F ||H_cc||_F) 度量单位箱域块耦合，中位为 {np.median([float(r['coupling']) for r in coupling]):.3f}。加正则的正规矩阵条件数中位 {np.median([float(r['condition']) for r in coupling]):.3g}。

固定周期 8 轻观测的线性子问题占 Stage 2 {linear:.1%}。度量列每次精确重算的局部用时中位 {local_med['metric']*1e6:.2f} µs。N14-G 的完整 P96 比较见八项表。仅凭小块低成本无法证明端到端收益，故未扩展 Schur 或更复杂分块求解。

[逐点块耦合](development/N15_Coupling_Values.csv) · [A–H 实测](N14_A_H_Pilot_Results.csv)
""")
modelnames=("Logistic","ExtraTrees","MLP","GRU","Transformer")
nstate=Counter(r["split"] for r in states)
ncomp={sp:len({r["composition"] for r in states if r["split"]==sp}) for sp in nstate}
ml=[]
for arch in modelnames:
    a=[r for r in training if r["model"]==arch and r["split"]=="D_dev"]
    b=[r for r in training if r["model"]==arch and r["split"]=="D_cal"]
    ml.append([arch,len(a),f"{np.mean([float(r['mean_regret_ms']) for r in a]):.4f}",
       f"{np.mean([float(r['mean_regret_ms']) for r in b]):.4f}",f"{max(int(r['peak_alloc_bytes']) for r in a)/2**20:.1f}"])
save("Learning_Controller_Training_Report.md",f"""
# 学习式 Jacobian 刷新训练

固定数据身份后，D_train 有 {ncomp['D_train']} 个组成、{nstate['D_train']} 个状态，D_dev 有 {ncomp['D_dev']} 个组成、{nstate['D_dev']} 个状态，D_cal 有 {ncomp['D_cal']} 个组成、{nstate['D_cal']} 个状态。每个真实状态从同一变量、Jacobian、残差、半径及计数器分叉，测量 reuse/full 下至多 6 步的代价及潜在质量损失。恢复检查核对残差及重复执行的终点。三个划分各保留一个可恢复的状态样本。学习动作只用已证实可以真实执行的 reuse/full。

神经控制器各完成三个训练种子，训练对组成计权，使用对数时间回归、决策排序和短程风险。短窗口标签未假定教师为全程最优。校准按独立组成评估。Logistic 只预测动作概率，日志中的分数绝对差没有计时代价含义。GRU 首次 CPU trace 将初始隐藏状态固定在 CPU，本轮使用同一已训练权重重新导出，复核设备相同决策。失败探测保留在资源表。

"""+md(("模型","种子数","开发平均 regret ms","校准平均 regret ms","峰值分配 MiB"),ml)+"""

[逐模型指标](models/training_metrics.csv) · [状态与动作标签](Counterfactual_State_Manifest.csv) · [数据身份](Learning_Controller_Dataset_Manifest.csv)
""")
def warm(label):
    by=defaultdict(list)
    for r in cla:
        if r["split"]=="D_dev" and (r["arm"]==label or r["arm"].startswith(label+"_")):
            by[r["arm"]].append(r)
    return [float(np.median([sum(float(x[k]) for x in v) for v in by.values()])) for k in
            ("median_solver_wall_s","policy_wall_s")]
ml2=[]
for arch in modelnames:
    a,b=warm(arch)
    cold=sel(learn,"deep_learned_"+arch+"_46602","trf_jac")
    ml2.append([arch,f"{a:.4f}",f"{b:.4f}",val(cold,"n"),effect(cold)])
d={(r["model"],r["device"]):float(r["median_s"])*1e6 for r in devices}
cpu_gpu="、".join(f"{a} {d[a,'cpu']:.0f}/{d[a,'cuda']:.0f} µs" for a in ("MLP","GRU","Transformer")) if d else "探测失败"
save("Learning_Controller_Closed_Loop_Report.md",f"""
# 学习式刷新控制的闭环评价

40 个开发组成完成热求解，其中 12 个开发组成另行执行完整 P96，冷网络加载、安全判断与 B3 回退均入账。三个种子热服务总时间取中位。各模型按同组成配对。

"""+md(("模型","40 组 Stage 2 秒","推理秒","完整 P96 配对","相对解析 TRF 降时"),ml2)+f"""

固定周期对照 {best} 的热 Stage 2 为 {warm(best.removeprefix('deep_'))[0]:.4f} 秒，B+C 规则为 {warm('COMB01')[0]:.4f} 秒，全量解析为 {warm('full')[0]:.4f} 秒。单决策 CPU/GPU 中位数为 {cpu_gpu}。设备时长包含数据拷贝及回收。Transformer 在真实闭环比 MLP 和 GRU 慢，所测学习控制器未超过最强成熟参考，停止晋级。模型中间分类或后悔指标不能替代完整求解成本和质量。

[热闭环逐组成](development/Controller_Closed_Loop_Per_Composition.csv) · [实际入口](development/full_learning/Paired_Results.csv) · [单次设备推理](models/inference_devices.csv)
""")
methods=[]
for id,arm,title in zip("ABCDEFG",("deep_A","deep_B","deep_C","deep_D","deep_E","deep_F","deep_G"),
    ("分支变化分级","稳健分块割线误差","联合信赖反馈","按实测成本调刷新","局部残差行","有限多割线","混合度量列")):
    r=sel(b1,arm,"trf_jac")
    f=sel(b1,arm,"deep_p2")
    b=sel(b1,arm,"b3")
    methods.append(dict(direction="N14-"+id,method=title,arm=arm,dev_n=val(r,"n"),relative_B3=effect(b),
      relative_deep_p2=effect(f),relative_analytic_TRF=effect(r),CI95_vs_TRF=ci(r),jacobian_calls=val(r,"full_jacobian_calls"),
      local_jacobian_s=val(r,"partial_jacobian_s"),matched=f"{val(r,'structural_matches')}/{val(r,'structure_pair_n')}",
      scope="开发完整 P96 与真实快照",decision=("REVIEW_TECHNICAL_EXTERNAL" if arm==narm else "NOT_PROMOTED")))
h=sel(learn,"deep_learned_MLP_46602","trf_jac")
methods.append(dict(direction="N14-H",method="学习动作代价和风险",arm="MLP/GRU/Transformer/Logistic/ExtraTrees",
    dev_n=val(h,"n"),relative_B3="无同批入口臂",relative_deep_p2=effect(sel(learn,"deep_learned_MLP_46602","deep_p2")),
    relative_analytic_TRF=effect(h),CI95_vs_TRF=ci(h),jacobian_calls=val(h,"full_jacobian_calls"),local_jacobian_s="—",
    matched=f"{val(h,'structural_matches')}/{val(h,'structure_pair_n')}",scope="三种子热闭环及代表种子冷 P96",decision="STOP_LEARNING_GATE"))
put("N14_A_H_Pilot_Results.csv",methods)
put("N14_A_H_Decision_Matrix.csv",[dict(direction=x["direction"],method=x["method"],dev_n=x["dev_n"],relative_TRF=x["relative_analytic_TRF"],
          CI95=x["CI95_vs_TRF"],structural_pairs=x["matched"],decision=x["decision"],scope=x["scope"]) for x in methods])
save("development/report_values.json",__import__("json").dumps(dict(branch_cases=len(pers),branch_positive=nchange,branch_attempts=tries,
    branch_rejections=reject,full_derivative_share=exact,linear_share=linear,partial_timing_us={k:v*1e6 for k,v in local_med.items()},
    train_states=dict(nstate),train_compositions=ncomp),indent=2))
