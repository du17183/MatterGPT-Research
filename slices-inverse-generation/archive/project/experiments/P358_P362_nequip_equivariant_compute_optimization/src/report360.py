"""Package the minimum pilots, local speed results and evidence-based verdicts."""
import csv
from collections import defaultdict
from statistics import median
from common358 import A,B,C,ROOT,read,read_csv,write_csv,put

MAP={
"K01":("e3nn","CuEq","OEQ","AOT"),
"K02":("e3nn","NequIP","MACE"),
"K03":("OEQ","CuEq","Allegro"),
"K04":("e3nn_source","CuEq","OEQ"),
"K05":("NequIP","Autograd","MACE"),
"K06":("OEQ","CuEq","NequIP"),
"K07":("NequIP_ASE","OEQ","FP"),
"K08":("OEQ_source","Triton","CUTLASS"),
"K09":("AOT","Autograd","AOT_source"),
"K10":("Triton","CuEq_source","OEQ_source"),
"K11":("NequIP","NequIP_ASE","Autograd"),
"K12":("Autograd","AOT","HVP"),
"K13":("HVP","NequIP","Trust"),
"K14":("ASE","HVP","Trust"),
"K15":("FP","NequIP","CuEq"),
"K16":("MACE","Allegro","CuEq"),
"K17":("OEQ","e3nn","AngleDistill"),
"K18":("Distill","AngleDistill","DistillEnsemble"),
"K19":("Allegro","MACE","AngleDistill","Equiformer","EquiformerV2_source"),
"K20":("ASE","Trust","HVP"),
}
STATUS={
"K01":("ENGINEERING_ONLY","保留直接元素式、batch GEMM 和 AOT eager 的真实局部计时。现有 e3nn 已将四条路径降到具体低阶收缩，直接专用低阶算式没有独立算法增量。"),
"K02":("STOP","实际 Y0 常数可推出坐标贡献为零，排除原生已不存在的禁戒路径。手写短路径完整模型未能保持同一数值与速度门。"),
"K03":("STOP","实际逐边径向权重的结构支撑以零阈值核对，未发现整条可省路径。训练产生的小值不能推出前向及其导数的结构零。"),
"K04":("ENGINEERING_ONLY","实际矢量到标量为三项对角内积。原生已降为该形式，调整系数顺序会改变低位。"),
"K05":("STOP","共享范数和切空间的联合 VJP 已运行，力差异极小，实测没有达到阶段或完整收益门。"),
"K06":("ENGINEERING_ONLY","有序块划分降低了单块消息的显式字节上界，实际反向保存张量及归约顺序不因此自动改善。CUDA 资源抑制仍待硬件。"),
"K07":("ENGINEERING_ONLY","真实矩阵稀疏转置已核对和计时；常规 incidence 矩阵方法及 FP 归约顺序变化没有独立贡献。"),
"K08":("HARDWARE_BLOCKED","实际形状的 warp 排布与填充上界已计算。无可访问 GPU，寄存器、真实 occupancy、核延迟均未执行。"),
"K09":("ENGINEERING_ONLY","可逆半精度编码只接受还原逐位一致的张量。保存字节是逻辑计数，执行 CPU 压缩钩子带来额外开销。"),
"K10":("ENGINEERING_ONLY","留一结构策略仅比较真实 CPU 的局部变体，成熟形状调度没有独立机制。GPU 自调参未执行。"),
"K11":("ENGINEERING_ONLY","已有 native edge VJP。完整位置及应变拉回只是另一微分实现；同源模式下要单独比较 freeze、数值和时间。"),
"K12":("STOP","真 JVP 已运行，每条方向只给出一个标量，对全部力需多个方向；位置全轴的演示不含应变。原生一次反向同时得到全部力与应力。"),
"K13":("ENGINEERING_ONLY","实际固定图 HVP 可用，数值误差随 FD 步长及 FP32 路径变化。属于成熟矩阵自由二阶方法，已知的额外代价没有转化为迭代收益。"),
"K14":("STOP","真实信赖候选步存在改善和退化，以原生精确能量和投影力复核。增加一轮 HVP 与精确真势试算，未证明减少调用。"),
"K15":("STOP","实际球谐舍入进入下游，不能保证力和应力等价。只量化 CPU 数值影响，未声称 TF32、BF16 或 GPU 加速。"),
"K16":("STOP","用实际边权做低秩 SVD 需先生成全部权重，重构残差与张量积偏差不可忽略；力与 CIF 非劣效没有证书。"),
"K17":("STOP","当前点的 Cauchy/权重上界只约束输出值，忽略径向权重导数会直接改变原生返回力。真实模型的 force error 否证。"),
"K18":("STOP","三颗固定训练随机种子的独立 CPU Student 拟合出结构留出误差。保守能量形式没有使真实力误差足够小。"),
"K19":("STOP","第一层常规截断读出在相同训练/留出合同上，实测不能替代完整两个消息层。"),
"K20":("STOP","信赖域判断需同邻接和有限几何移动。真实序列绝大部分不符合入场，同一候选的真 fmax 与能量验收仍需调用完整模型。"),
}

SCOPE={
"K03":"实际资格筛查","K08":"真实形状解析门；真实 GPU 未运行","K10":"真实模型局部时耗驱动的离线验证",
"K12":"运行时 AD 局部对照","K13":"固定图计算及有限差分","K14":"一个实际模型候选步","K20":"历史真轨迹回放，没有部署代理",
}
METHOD={
"K01":"tp360.py","K02":"tp360.py · model_pilots360.py","K03":"tp360.py","K04":"tp360.py","K05":"model_pilots360.py",
"K06":"tp360.py","K07":"model_pilots360.py","K08":"tp360.py","K09":"model_pilots360.py","K10":"tp360.py","K11":"force358.py · k11_frozen_check.py · k11_mode_diagnostic.py",
"K12":"model_pilots360.py","K13":"model_pilots360.py","K14":"model_pilots360.py","K15":"model_pilots360.py","K16":"tp360.py","K17":"tp360.py · model_pilots360.py",
"K18":"surrogate360.py · student_eq360.py","K19":"surrogate360.py · student_eq360.py","K20":"surrogate360.py",
}

def summary_time(p):
    v=[]
    for r in p:
        if r.get("baseline_ns") and r.get("candidate_ns") and float(r["baseline_ns"])>0:
            v.append(1-float(r["candidate_ns"])/float(r["baseline_ns"]))
    return median(v) if v else None

def main():
    with (ROOT/"manifests/directions.tsv").open(newline="") as f:
        configured=list(csv.DictReader(f,delimiter="\t"))
    with (ROOT/"manifests/references.tsv").open(newline="") as f:
        bib={r["id"]:r for r in csv.DictReader(f,delimiter="\t")}
    files=("tp_small.csv","tp_cost_plan.csv","real_model_accuracy.csv","activation_memory.csv","curvature_ad_trials.csv",
           "student_teacher.csv","trust_region_trace.csv","k11_frozen_pairs.csv","k11_mode_comparison.csv")
    raw=defaultdict(list)
    for f in files:
        for r in read_csv(C/f):
            raw[r["id"]].append(dict(r,table=f))
    eq=defaultdict(list)
    for f in ("equivariance.csv","student_equivariance.csv"):
        for r in read_csv(C/f):
            eq[r["id"]].append(dict(r,table=f))
    assert set(raw)==set(STATUS),set(raw)
    actual=read(A/"details_summary.json")["part"]["joint_ase_s"]
    ls=[];refs=[];cards=[];result=[]
    for row in configured:
        k=row["id"];d=C/k
        pilots=raw[k]
        active=[r for r in pilots if r.get("executed",r.get("operated","True"))!="False"]
        eqs=eq[k]
        refs.extend(dict(id=k,reference=r,url=bib[r]["url"],mechanism=bib[r]["scope"],date="2026-12-09") for r in MAP[k])
        links=" · ".join(f"[{r}]({bib[r]['url']})" for r in MAP[k])
        decision,why=STATUS[k]
        tim=summary_time(active)
        scopes=SCOPE.get(k,"在当前模型真实输入上执行的 CPU 首检")
        cf=dict(**row,decision=decision,artifacts=f"../P360_twenty_direction_pilots/{k}/GO_STOP_Decision.md",
                cpu_scope=scopes,rows=len(pilots),n_model_force_checks=sum(bool(y.get("force_max")) for y in pilots),
                n_eq_checks=len(eqs),local_reduction_median_DIAGNOSTIC=tim,gpu_hours=0,why=why)
        if k=="K08":cf["n_model_force_checks"]=0
        ls.append(cf)
        works=f"{len(pilots)} 条记录，共 {len({r.get('case_id') for r in pilots if r.get('case_id')})} 个案例键。"
        if k=="K08":works+="GPU 核没有运行。"
        if tim is not None:works+=f"可配对局部时间行合并中位降幅 {tim:+.2%}，不同诊断子方案不得当作整程统计。"
        force=[r for r in pilots if r.get("force_max") or r.get("energy_error_per_atom_eV") or r.get("candidate_force_max_error")]
        measure=[r for r in pilots if r.get("candidate_ns") or r.get("wall_ns") or r.get("forward_ns")]
        memory=[r for r in pilots if r.get("saved_bytes_before") or r.get("buffer_bound_baseline_bytes") or r.get("path_channels")]
        placeholder= lambda metric:[dict(id=k,status="NOT_MEASURED_FOR_THIS_SCOPE",metric=metric,scope=scopes,reason=why)]
        write_csv(d/"Correctness.csv",pilots)
        write_csv(d/"Performance.csv",measure or placeholder("timing"))
        write_csv(d/"Force_Accuracy.csv",force or placeholder("model_force_accuracy"))
        write_csv(d/"Equivariance_Test.csv",eqs or placeholder("full_model_transform"))
        write_csv(d/"Memory_Profile.csv",memory or placeholder("per_method_memory_no_deployment"))
        title=f"{k} {row['title']}"
        form=f"{row['formula_or_rule']}。强参照为 {row['baseline']}。适用范围为 {row['scope']}。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 {actual:.2%} 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。"
        put(d/"Algorithm.md",f"# {title}\n\n{form}\n\n{links}")
        put(d/"Implementation.md",f"# 实现\n\n运行入口 {METHOD[k]}。保留真实输入身份、CPU 资源、模型及强参照。每种变换或差分与同一结构相连。{scopes}。局部探针统计与 P96 正式配对分开。")
        put(d/"Failure_Analysis.md",f"# 适用边界\n\n{why} {works}")
        put(d/"Compute_Cost.md",f"# 算力\n\n{works} 壁钟按 CSV 纳秒计，GPU 0。没有单独测得的内存或未运行的后端均在对应表标明。")
        put(d/"GO_STOP_Decision.md",f"# {k} {decision}\n\n{why} {works}\n\n[正确性](Correctness.csv) · [性能](Performance.csv)")
        cards.append(f"## {title}\n\n{form}\n\n{links}")
        result.append(f"| {k} | {row['title']} | {decision} | {works} {why} |")
    write_csv(B/"P359_20_Directions_Registry.csv",ls)
    write_csv(B/"P359_Related_Work_Comparison.csv",refs)
    write_csv(B/"P359_Feasibility_Analysis.csv",[{key:x[key] for key in ("id","category","baseline","scope","cpu_scope","decision","why")} for x in ls])
    put(B/"P359_Algorithm_Definitions.md","# 算法定义及对照\n\n"+"\n\n".join(cards)+"""

## 复杂度及正向增益的限度

K01–K06 的工作量按 E 条边、C 个通道和 l=0/1 的路径计算，在本模型是 O(EC)，原生已经显式消掉未出现的高阶组合。K03、K17 的 eligibility 检查也扫描 O(EC)，后者界为实数数学下的局部输出界，不自动约束力梯度。K07 incidence 回拉 O(E) 但储存、规约及共同计算 VJP 都计入。K08 warp 尾部利用率属于分析值。K09 扫描保存激活 O(S)，S 为逻辑 saved 元素；K10 样本选择的代价随路径和每结构记录数增长。K11 仍需一次真实能量图前向和边 VJP，外加 O(E) 的端点和力矩计算。K12 纯位置全轴需要 3N 个方向，原生联合反向一次得到完整梯度。K13/14 每条曲率方向需要额外二阶反传，候选步的实际校验仍需一次原生计算；无迭代收益证据。K15 同步保持前向和反向路径，量化诊断没有节省推理图 FLOPs。K16 测试的 SVD 按矩阵大小是稠密算子，顶替不了已经生成的径向输出。K18/19 分别缩为径向线性回归和一级隐藏层的线性读出；前者推理为 O(E×basis)，后者还包含第一条 full convolution。K20 割线路径 O(N)，计时不包括本必须执行的真模型验收。每项的预期安全收益为对应的原计算阶段可省时间，不能与未实现的全程跳过法相加。
""")
    put(B/"P359_Literature_Audit.md","""
# 文献与公开实现

2026-12-09 核查论文、项目和已安装源码。最接近基线为 e3nn 的选择规则与 codegen、OpenEquivariance 的 fused CG/散射、NVIDIA cuEquivariance 的 segmented tensor，编译和 autograd 采用公开 AOTAutograd/PyTorch 文档。L-BFGS、HVP、信赖域和蒸馏都有直接先例。第三方仓库用于核对其声明与公开实现，GPU 后端没有在本环境跑分。每方向至少三项关系见 [60+ 条关联](P359_Related_Work_Comparison.csv)。此扫描不是全球专利或查新认证。

"""+"\n".join(f"- [{r['id']}]({r['url']}) · {r['scope']}" for r in bib.values()))
    put(B/"P359_Historical_Deduplication.md","""
# 旧路线核查

P357 的普通 Neighbor List、边排序、Batch、设备迁移、联合力/能量、局部增量与线程数不再重跑。K07 是对 dE/de 的离散端点转置，非消息排序。K11 是对 OAM-S 已存在的边求导接口验证，非 P352 的传统几何目标微分。K05 是同一范数对应的解析切空间反传，不为普通缓存立项。K08/K10 用本模型实际路径和形状做可运行性筛查，与过去 GPU 通用编译工作并列，未获得独立机制。K14/K20 对物理优化轨迹而非 Stage 2 梯度或历史 P357 拟合暴露，保留真力验收。K18/19 存已有蒸馏先例与交叉边界；仅为诊断。检查路径为 [P357 逐项](../../P353_P357_gfnff_nequip_optimization/P357_independent_confirmation/P357_20_Directions_Comparison.csv) · [P352 裁决](../../P348_P352_structure_aware_differentiation/P352_independent_confirmation/P352_GO_STOP_Decision.md) · [相关归档索引](../manifests/historical_index.txt)。
""")
    put(B/"P359_GO_STOP_Decision.md","""
# P359 裁决

当前实际低阶架构保留 20 项首检。GPU 运行途径有明确硬件阻塞。每项实际可运行的范围进入 CPU 对照，既有算法或无实测收益不能直接获论文第二点。
""")
    put(C/"P360_20_Directions_Results.md","# 逐项裁决\n\n| 编号 | 方法 | 裁决 | 证据边界 |\n|---|---|---|---|\n"+"\n".join(result))
    write_csv(C/"combined_correctness.csv",[r for z in raw.values() for r in z])
    write_csv(C/"combined_force.csv",[r for z in raw.values() for r in z if (r.get("force_max") or r.get("energy_error_per_atom_eV") or r.get("candidate_force_max_error"))])
    write_csv(C/"combined_equivariance.csv",[r for z in eq.values() for r in z])
    print("20 pilot records",len(ls),len(refs))
if __name__=="__main__":main()
