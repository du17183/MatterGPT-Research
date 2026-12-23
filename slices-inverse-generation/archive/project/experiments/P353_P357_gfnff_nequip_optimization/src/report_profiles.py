"""Write source-anchored P353 and P354 reports."""
from statistics import median
import json
from common353 import A,B,csvread,put,read

def main():
    s=read(A/"profile_summary.json")
    fs=s["phase_fraction"]
    g=s["gfn_subphases_s"]
    gf=g["gfn_build_s"];wall=s["total"]
    nb=csvread(B/"P354_Neighbor_List_Profile.csv")
    p=csvread(B/"P354_Model_Inference_Profile.csv")
    bit=csvread(B/"P354_Force_Energy_Consistency.csv")
    full=csvread(B/"full_relax_runtime.csv")
    h5=csvread(A/"native_lapack_profile.csv")
    nested=read(B/"exact_ase_timing_summary.json")
    startup=[read(s) for s in (A/"profile/workers").glob("*/*/worker_ready.json")]
    stage=lambda name:sum(float(r[name]) for r in full)
    mid=lambda rows,k:median(float(x[k]) for x in rows)
    ms=lambda rows,k:f"{mid(rows,k)/1e6:.3f}"
    nb_share=sum(float(r["neighbor_graph_ns"]) for r in p)/sum(float(r["ase_calculate_ns"]) for r in p)
    m_share=sum(float(r["joint_model_ns"]) for r in p)/sum(float(r["ase_calculate_ns"]) for r in p)
    aa=sum(all(r[k+"_bitwise_AA"]=="True" for k in ("forces","total_energy","stress")) for r in bit)
    total=dict(cases=s["n"],captures=len(nb),inference_states=len(p),joint_in_production=int(stage("force_calls")),
           graph_ms=mid(p,"neighbor_graph_ns")/1e6,joint_ms=mid(p,"joint_model_ns")/1e6,calc_ms=mid(p,"ase_calculate_ns")/1e6,
           graph_calc_share=nb_share,joint_calc_share=m_share,model_bitwise=aa,nested_partitions=nested["phase_fractions"],gf_native_share=g["native_init_parameters_s"]/gf)
    put(B/"nequip_profile_summary.json",json.dumps(total,indent=2))
    put(A/"P353_GFNFF_Source_Audit.md",f"""
# GFN-FF 真实目标构建

P96 验证周期商图后调用冻结的 P95 原生重建。get_inner_p_target 先生成 NBF 和中心单胞键索引。get_nbf_blist 按固定顺序遍历 27 个像和输入边，丢弃有限立方体外的边，去掉零邻接虚拟原子，按原槽序截断到 19 邻接。零平移、自镜像和多重边保留原序。真实几何半径和坐标从未传入 NBF。角关系来自 vendor 拓扑，P96 在导出后定向匹配中心键和两条共享中心的角边。键目标是缩放后的平衡键长平方，角目标是带方向符号的键长乘积乘角余弦。键与角刚度各自归一化。这里产出 Gram 目标与残差权重。GFN-FF 的单点能量和梯度在这条链上没有调用。 [P96](../source_snapshot/reconstruction_backend.py#L50) · [NBF](../source_snapshot/core.py#L934) · [目标组装](../source_snapshot/core.py#L1130)

ABI 输入是有序 20×N 邻居表、元素号、总荷 0 和参数路径。沿用 legacy86_overlay 原参数模式。from_nbf 检查类型、邻接槽度与索引，再按行打包。Fortran 构造确定性的临时坐标并调用正常初始化，随后 topology_sizes 和 topology_copy 导出，再释放计算器。物理 XYZ、晶胞改变而图、顺序、元素和参数保持时，这个输入态保持。改变有序图时需要新证据。 [Python ABI](../source_snapshot/calculator.py#L153) · [Fortran 补丁](../source_snapshot/0001-export-topology-api.patch#L821) · [库身份](../source_snapshot/portable_manifest.json)

一次性成本包括 Python import、ctypes 动态装载和 OS 页缓存预热。参数选择与原生拓扑初始化在每个进入目标阶段的请求各一次，共 {s['nwarm_gfn']} 条。strace 被宿主 ptrace 拒绝，文件实际打开次数不可核实。native allocator 的分配次数未由 ABI 暴露。显式导出四个数组，保留内存下界和 Python 分配探针。 [调用](P353_Target_Build_Profile.csv) · [内存](P353_Memory_Profile.csv) · [跟踪日志](../logs/native_open_trace.log)
""")
    put(A/"P353_GFNFF_Call_Graph.md","""
# 调用关系

P96.reconstruct → CpuGeometry → frozen evaluate.calculate → SLICES.to_structures → get_inner_p_target。

- get_nbf_blist → 有限 27 像 → 端点重编号 → NBF 19 槽。
- run_gfnff_helper → parse_nbf_text → 参数模式 → GFNFFTopology.from_nbf → GFNFFCalculator.from_nbf → c_gfnff_calculator_init_nbf_param → Fortran calc%init。
- topology_sizes / topology_copy → 四数组和 Python list → deallocate → 中心键及角方向连接 → Gram 目标和权重。
- SciPy L-BFGS-B 随后使用另一几何拟合标量，完成后 OAM-S 精修、写出 CIF 或失败与结构族记录。

计时保留嵌套函数和墙钟。C 观测器只转发到实际 vendor LAPACK。 [C 实现](../src/lapack_observer.c) · [完整符号](../logs/gfnff_exported_symbols.txt)
""")
    positive=[r for r in h5 if r["topology_same"]=="True"]
    fractions=[sum(int(r[k+"_ns"]) for k in ("dsyev","dsytrf","ssytrf"))/int(r["native_init_and_export_ns"]) for r in positive]
    put(A/"P353_Bottleneck_Analysis.md",f"""
# P353 真 P96 样本

60 条开发请求，各层 20 条。状态与档案一致 {s['same_history_status']}/60，CIF {s['actual_cif_total']} 份均与档案逐字节一致。失败、结构族和无 CIF 请求保留。累计请求墙钟 {wall:.3f} s。L-BFGS-B {fs['lbfgsb_s']:.2%}，GFN-FF {fs['gfn_build_s']:.2%}，NequIP {fs['relax_s']:.2%}，其它 {fs['other_s']:.2%}。

GFN 内原生初始化 {g['native_init_parameters_s']:.3f} s（占 GFN {g['native_init_parameters_s']/gf:.2%}），NBF {g['nbf_wall_s']:.3f} s，导出含转换 {g['export_total_s']:.3f} s，中心目标组装净 {g['target_assemble_exclusive_s']:.3f} s。即使把 NBF 和 Python 目标组装全省，按此面板也只占完整 P96 {(g['nbf_wall_s']+g['target_assemble_exclusive_s'])/wall:.2%}。 
独立 native 边界插桩 {len(positive)}/{len(h5)} 条导出一致。三项 LAPACK 边界覆盖 helper 中位 {median(fractions):.2%}、最大 {max(fractions):.2%}，分解之一 DSYTRF 次数范围 {min(int(r['dsytrf_calls']) for r in positive)}–{max(int(r['dsytrf_calls']) for r in positive)}。ABI 以下的其它时间仍未分解。 [逐样本](native_lapack_profile.csv) · [cProfile](native_median_cprofile.txt)
""")
    put(A/"P353_GO_STOP_Decision.md","""
# P353 决策

GO 到有可执行强基线的最小反证。原生初始化承载主要优化预算。保序 Python 组装进入低成本工程对照。所有 native 参数与求解配置沿用冻结值。
""")
    put(B/"P354_NequIP_Source_Audit.md",f"""
# 冻结 NequIP 路径

P96 的 P95 包装采用 OAM-S 0.1 CPU 几何精修，最终 OAM-L 能量代理在该合同内禁用。S 每次 calculate 计算总能量、力、应力，三者共享同一模型图。ExpCellFilter 拉回原子与晶胞梯度，正常 BFGS 采用 fmax=0.2 eV/Å 和 100 步上限，折叠重试和 large-cell 走其他冻结分支。S 内部能量没有进入下游属性评价。实际 TorchScript 输出三类均为 float64，NequIP 0.17.1，匹配本次运行时权重 SHA。 [P95 合同](../source_snapshot/replay95.py#L201) · [评估入口](../source_snapshot/evaluate.py#L42) · [ASE 适配](../source_snapshot/nequip_0_17_1/ase.py#L102) · [权重识别](checkpoint_identity.json)

从 ASE 获取元素号、pos、晶胞和 PBC，类型映射后调用 matscipy，生成 4.5 Å 有向周期图及带符号 cell shifts。随后计算边向量、径向与角向特征、消息传递和能量梯度。输入 to(cpu) 无实际 H2D/D2H。 [邻接源码](../source_snapshot/nequip_0_17_1/_nl.py#L135) · [周期位移](../source_snapshot/nequip_0_17_1/utils.py#L69) · [能量梯度](../source_snapshot/nequip_0_17_1/grad_output.py)

{len(p)} 个真实状态重复测试，三类输出同时逐位一致 {aa}/{len(p)}。状态采自完整 P96，至多记录同请求前 24 态，较长轨迹的观测窗末态不保证是最终结构。
""")
    put(B/"P354_NequIP_Call_Graph.md","""
# NequIP 精修调用图

SLICES.relax → overlap guard → ASE adaptor → ExpCellFilter → ASE BFGS → ASE Calculator 缓存判断 → from_ase → 化学类型映射 → NeighborListTransform(matscipy ijS) → TorchScript edge features / equivariant messages / energy / force & stress → 保存 ASE 结果 → 冻结 CIF 和几何守卫。力梯度在同一计算图，属于势模型正常推理。 [模型档案](checkpoint_identity.json) · [算子表](torch_ops.csv)
""")
    put(B/"P354_CPU_GPU_Profile.md",f"""
# CPU 计时合同

compute-1 单线程。实际设备和模型均为 CPU，torch 构建带 CUDA，CPU Profiler 尝试设备枚举后记录 gpuGetDeviceCount 100。无 CUDA 张量与 kernel，GPU 性能未测。perf、py-spy 不在 PATH，保留 cProfile、native 边界观测、Torch CPU op 与 RSS。主机 NUMA 与线程环境保存。 [入口](../src/runtime.sh) · [环境](../logs/host_metadata.txt) · [工具日志](../logs/probe354.log)

8 个重建 worker 的启动中位 {median(x['init_s'] for x in startup):.3f} s，含 import、反序列化及模型自检。单独 get_calculator 反序列化加自检 {read(B/'checkpoint_identity.json')['cold_deserialize_selftest_ns']/1e9:.3f} s。冷启动不分摊到每条阶段记录。单帧 torch profile 包含探针 clone，不把算子百分比外推到所有请求。 [RSS](../P353_gfnff_target_build_profiling/P353_Memory_Profile.csv) · [算子和分配](torch_cpu_checkpoint_profile.txt)
""")
    put(B/"P354_Bottleneck_Analysis.md",f"""
# 图和模型开销

真实图状态 {len(nb)} 个，边数中位 {mid(nb,'edges'):.0f}，非中心像边数中位 {mid(nb,'noncentral_images'):.0f}。{len(p)} 个状态另做重复计时。ASE 输入准备中位 {ms(p,'atoms_to_data_ns')} ms，内含 matscipy 邻居图 {ms(p,'neighbor_graph_ns')} ms，联合模型 {ms(p,'joint_model_ns')} ms，完整 ASE calculate {ms(p,'ase_calculate_ns')} ms。上述各中位数来自分别计时，不作共享分母的加和。随后对相同 90 个真实状态，用嵌套探针在同一次 ASE calculate 中拆出互斥阶段，保持 90/90 三类输出逐位一致。图构建占 {nested["phase_fractions"]["neighbor_ns"]:.2%}，联合模型占 {nested["phase_fractions"]["model_ns"]:.2%}，输入转张量占 {nested["phase_fractions"]["input_ns"]:.2%}，元素映射占 {nested["phase_fractions"]["mapper_ns"]:.2%}，CPU 载入占 {nested["phase_fractions"]["to_cpu_ns"]:.2%}，其它含输出物化占 {nested["phase_fractions"]["remainder_ns"]:.2%}。 [嵌套原表](P354_Exact_ASE_Timing.csv)

真 P96 共 {int(stage('force_calls'))} 个 S 调用，联合模型累计 {stage('joint_s'):.3f} s，精修阶段 {stage('relax_s'):.3f} s。重建请求是统计样本。
""")
    put(B/"P354_GO_STOP_Decision.md","""
# P354 决策

GO 到图和模型正确性首检。联合 S 能量、力、应力已共享一次调用，停止对其重复前向融合。matscipy 图只占少量热计算时间，分别核对邻接、力和应力以及整程几何质量。
""")
if __name__=="__main__":main()
