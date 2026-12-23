"""Archive the scientific scope and all requested P174–P179 output contracts."""
from core179 import *
from narrative179 import (lk,mt,history,lit,novelty,defn,facts,dataid,representation,diffusion,
                          projection,resource_plan,answers,metrics)

def mk(path,title,text):
    md(path,f"# {title}\n\n{text}")

def copy_csv(source,dest):
    table(dest,csv_rows(source))

def not_run(path,arms):
    table(path,[dict(arm=a,status="NOT_RUN",reason="P176 reverse-support and native-readout gate not passed") for a in arms])

p4,p5,p6,p7,p8,p9=(PHASE[j] for j in range(174,180))
train=("D0_DiGress","D1_gain_baseline","D2_gauge_aug","D3_gauge_equivariant","D4_cycle_gain","D5_final_projection","D6_PGD_Diff")
test=("B0_MatterGPT_C2","B1_MatterGPT_C2_D4","B2_DiGress_adapter","B3_gain_diffusion","B4_gauge_aware","B5_periodic_projection","B6_PGD_Diff")
status={
    174:("CONDITIONAL_GO","通用投影及周期图表示均有先例；保留部分轨道动态规约这一窄问题"),
    175:("PASS","原生图数学、冻结数据及跨折身份通过，7 个未知同折图比较未强行归并"),
    176:("IMPLEMENTATION_BLOCKED","有限精确概率与图表解验证通过；固定 27 类的可见边反向漏出合法完整图，默认规约改变原生裁决"),
    177:("NOT_RUN","P176 前置门未通过，GPU 训练不放行"),
    178:("NOT_RUN","保持原生成及 CIF 评价冻结，无新端点"),
    179:("IMPLEMENTATION_BLOCKED","没有足够依据把当前 PGD-Diff 作为第二创新点"),
}
st=mt(["阶段","状态","依据"],[(f"P{k}",*z) for k,z in status.items()])
ans=st+"\n\n## 十八项裁决\n\n"+"\n".join(f"{i}. {a}" for i,a in enumerate(answers,1))
work={
    174: {
       "P174_Literature_Review.md":("文献查新",novelty),
       "P174_Research_Problem.md":("研究问题","固定原子元素计数和节点数，从噪声并行生成带整数像移的多重周期图。在仅知可见图轨道时，如何定义归一化且完整支撑的逆过程、如何恢复可原生验证的代表？下游 C2 的贡献单独记录。\n\n"+history),
       "P174_Novelty_Boundary.md":("原创性边界","固定表示上加 categorical 噪声或已有 SMT 不计独立增量。强对照包括 DiGress 多通道、WyckoffDiff 表示对照、ConStruct/NSPSG 约束扩散与 PGD-VAE 周期建模。\n\n"+st),
    },
    175: {
       "P175_Periodic_Gain_Graph_Definition.md":("原生周期表示",defn+facts),
       "P175_Smith_Normal_Form_Analysis.md":("Smith 不变因子与秩",facts+"\n\n"+lk("P175_SNF_Distribution.csv")+" · "+lk("P175_Periodic_Rank_Distribution.csv")),
       "P175_Data_Identity_Audit.md":("身份和集合划分",dataid),
       "P175_GO_STOP_Decision.md":("表示门","**PASS。** P175 表示和原折身份通过。同折的未知图比较不能用于新嵌套划分；原数据的元素、周期边与 C2 全部保持。"),
    },
    176: {
       "P176_Gain_Graph_Representation.md":("两种周期事件表示",representation),
       "P176_Discrete_Diffusion_Definition.md":("正向与反向概率",diffusion),
       "P176_Projection_Correctness.md":("投影的正确性与范围",projection),
       "P176_CPU_Pilot_Results.md":("CPU 精确首检",facts+diffusion+projection),
       "P176_GO_STOP_Decision.md":("P176 裁决","**IMPLEMENTATION_BLOCKED。** 冻结部分图的字面代表造成反向合法后继缺失。重新规约时的可见状态和轨道权重还未形成可扩展模型。默认终态代表也有 6 项原生裁决变化。保留有界替换诊断，不放行 P177。"),
    },
    177: {
       "P177_Training_Configuration.md":("训练配置草案",resource_plan),
       "P177_Model_Architecture.md":("反向模型设计草案",representation+diffusion),
       "P177_Compute_Cost.md":("训练资源","实耗 0 GPU·h，阶段上限 18。"),
       "P177_GO_STOP_Decision.md":("P177","**NOT_RUN。** 没有模型权重、训练曲线或独立训练 Seed。"),
    },
    178: {
       "P178_Pareto_Analysis.md":("真实结构质量与效率","**NOT_RUN。** 不能从 toy 得出 P96、唯一率、属性或端到端有效 CIF 的收益。\n\n"+resource_plan),
       "P178_GO_STOP_Decision.md":("P178","**NOT_RUN。** 无新生成、CIF 或同 FLOPs 结果。"),
    },
    179: {
       "P179_Research_Answers.md":("P179 研究问题",ans),
    },
}
root={
 "P179_README.md":("P174–P179 PGD-Diff",st+"\n\n"+ " · ".join(lk(n) for n in ("P179_GO_STOP_Decision.md","P179_Claim_Evidence_Matrix.md","SHA256SUMS"))),
 "P179_Literature_Novelty_Audit.md":("查新与历史",novelty+history),
 "P179_Periodic_Gain_Graph_Definition.md":("周期增益图和数据身份",defn+facts+dataid),
 "P179_Gauge_Transformation_Proof.md":("Gauge 变换与可见状态证明",defn+diffusion),
 "P179_Cycle_Gain_Invariant_Analysis.md":("循环增益与子群",facts+defn),
 "P179_Periodic_Rank_Analysis.md":("周期秩",facts+"\n\n"+lk(p5/"P175_Periodic_Rank_Distribution.csv")),
 "P179_Discrete_Diffusion_Formulation.md":("离散扩散与投影的数学合同",representation+diffusion+projection),
 "P179_Ablation_Results.md":("机制比较",projection+"\n\n没有训练 D0–D6，不能将 toy 或真实历史读出检查当作学习消融。"),
 "P179_Claim_Evidence_Matrix.md":("可写结论与数据边界",mt(["主张","证据","可言范围"],[
     ("多重边和数据身份",lk(p5/"P175_Per_Structure_Manifest.csv"),"已认证历史结构，不是生成成功率"),
     ("Gauge 和环增益一致",lk(p5/"P175_Cycle_Gain_Invariants.csv"),"整数证明和既定真实实例"),
     ("商图吸收过程精确",lk(p6/"P176_Exact_Enumeration_Results.csv"),"有限模群的小图核，通过概率归一"),
     ("固定可见代表的反向漏解",lk(DATA/"reverse_boundary.json"),"C2/native 实际支持反例"),
     ("原生裁决对图表敏感",lk(p6/"P176_Bounded_Chart_Projection.csv"),"有原生头部的历史图对，6 项失败仍保留"),
     ("新 CIF、属性、同预算吞吐",lk(p8/"P178_Independent_Generation_Results.csv"),"NOT_RUN，模型尚不具备比较资格")
 ])),
 "P179_GO_STOP_Decision.md":("PGD-Diff 最终裁决",
   "**IMPLEMENTATION_BLOCKED。** 真实反向域未认证，P177/P178 为 NOT_RUN。"
   "当前可以写的是周期图建模的正确性、选规–遮蔽的形式化边界和冻结验证反例。尚未取得可部署的独立算法或同预算结构收益，因此不作为第二创新点放行。\n\n"+ans),
 "P179_Optional_Formal_Confirmation_Protocol.md":("可证伪的未来正式实验",resource_plan),
}
for f,(title,text) in root.items(): mk(ROOT/f,title,text)
for k,stage in work.items():
    for f,(title,text) in stage.items(): mk(PHASE[k]/f,title,text)

table(p4/"P174_Prior_Art_Comparison.csv",lit)
table(ROOT/"P179_Prior_Art_Comparison.csv",lit)
copy_csv(p5/"P175_Cycle_Gain_Invariants.csv",p6/"P176_Cycle_Gain_Consistency.csv")
copy_csv(p6/"P176_Exact_Enumeration_Results.csv",ROOT/"P179_Exact_Enumeration_Results.csv")
table(ROOT/"P179_Gauge_Aware_Denoising_Results.csv",
    [dict(scope="synthetic_exact_orbit_reverse",**m) for m in metrics]+[dict(scope="learned_denoiser",status="NOT_RUN")])
table(ROOT/"P179_Periodic_Projection_Results.csv",
    [dict(scope="frozen_real_graph_cpu_chart",**z) for z in csv_rows(p6/"P176_Bounded_Chart_Projection.csv")]+
    [dict(scope="synthetic_MAP",**z) for z in csv_rows(p6/"P176_Exact_Projection_Cases.csv")]+
    [dict(scope="post_outcome_native_readout",**z) for z in csv_rows(p6/"P176_Chart_Native_Recovery_Diagnostic.csv")])
for t in ("Training_Curves","Seed_Comparison","Periodic_Graph_Denoising_Results","Gauge_Consistency_Results","Cycle_Gain_Results"):
    not_run(p7/f"P177_{t}.csv",train)
not_run(ROOT/"P179_Training_Curves.csv",train)
for t in ("Independent_Generation_Results","Periodic_Graph_Validity","Gauge_Invariance_Results","Cycle_Gain_Distribution","Crystal_Reconstruction_Results","Quality_Comparison","Compute_Efficiency"):
    not_run(p8/f"P178_{t}.csv",test)
    if t not in ("Gauge_Invariance_Results","Cycle_Gain_Distribution"):
        not_run(ROOT/f"P179_{t}.csv",test)
ledger=[]
for p in sorted((ROOT/"logs").glob("*.resources.txt")):
    a=dict(phase=p.name.split(".resources")[0],GPU_h=0)
    for line in p.read_text().splitlines():
        for needle,key in (("User time (seconds):","user_s"),("System time (seconds):","sys_s"),
                ("Elapsed (wall clock) time (h:mm:ss or m:ss):","wall"),
                ("Maximum resident set size (kbytes):","peak_RSS_KiB"),("Exit status:","exit")):
            if needle in line: a[key]=line.split(needle,1)[1].strip()
    ledger.append(a)
table(ROOT/"P179_CPU_Compute_Ledger.csv",ledger)
cpu=sum(float(z.get(k,0)) for k in ("user_s","sys_s") for z in ledger)
mk(ROOT/"P179_Compute_Cost_Summary.md","消耗与条件预算",
   f"本轮 GPU 实耗 0 GPU·h，已记录各 CPU 作业的用户态与系统态合计 {cpu:.2f} 秒。阶段并行墙钟不可相加。无 GPU 访问、训练、新生成、CIF 重建和 DFT。保留第一轮历史路径未匹配和原生校验拒绝。\n\n"+
   mt(["任务","墙钟","峰值 RSS KiB","退出"],[(z["phase"],z.get("wall","未记录"),z.get("peak_RSS_KiB","未记录"),z.get("exit","未记录")) for z in ledger])+"\n\n"+resource_plan)
for i,folder in PHASE.items():
    state,delta=status[i]
    before=sorted(p for p in folder.iterdir() if p.is_file())
    loc=" · ".join(lk(a.name) for a in before if a.name.endswith(".md"))
    for f,title,body in [
         ("Historical_Audit.md","历史与冻结身份",history),
         ("Literature_Review.md","文献与源码",novelty if i==174 else lk(p4/"P174_Literature_Review.md")),
         ("Mathematical_Definition.md","数学定义",defn if i<=175 else diffusion),
         ("Algorithm_Design.md","本阶段入口",loc+"\n\n"+delta),
         ("Experiment_Protocol.md","预注册",lk(MAN/"prereg.md")+" · "+loc),
         ("Ablation_Results.md","消融或边界",delta+"\n\n"+loc),
         ("Compute_Cost.md","资源","GPU·h 0。"+lk(ROOT/"P179_Compute_Cost_Summary.md")),
         ("GO_STOP_Decision.md","门禁",f"**{state}**。{delta}"),
    ]:
        mk(folder/f,title,body)
    table(folder/"Data_Manifest.csv",
          [dict(path=str(p),sha256=sha(p),scope=state) for p in before]+
          [dict(path=str(MAN/"Frozen_Input_Identity.csv"),sha256=sha(MAN/"Frozen_Input_Identity.csv"),scope="frozen")])
    table(folder/"Unit_Test_Results.csv",[dict(stage=i,status="PASS" if i in (174,175,176,179) else "NOT_RUN",
           boundary=delta,evidence=before[0].name)])
    save(folder/"Training_Configuration.json",dict(stage=i,status="NOT_RUN",GPU_h=0,notes=delta))
    not_run(folder/"Training_Curves.csv",["model training"])
    not_run(folder/"Generation_Results.csv",["independent generated structures"])
    table(folder/"Strong_Baseline_Comparison.csv",
          [dict(arm="frozen original or ordinary exact baseline",status=state,evidence=loc),
           dict(arm="matched learned models",status="NOT_RUN",evidence=resource_plan.split("\n",1)[0])])
