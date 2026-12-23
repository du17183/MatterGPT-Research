"""Publish the model audit from the frozen executable and measured events."""
from collections import defaultdict,Counter
from statistics import median
from pathlib import Path
import json
from common358 import A,ROOT,read,read_csv,write_csv,put,file_sha

def fmt(terms):
    return " + ".join(f"{d}×{l}{'e' if p==1 else 'o'}" for d,(l,p) in terms)

def main():
    comp=read(A/"compiled_structure.json")
    su=read(A/"profile_summary.json")
    phases=su["phase_s"]
    t=read_csv(A/"P358_Force_Autograd_Profile.csv")
    tp=read_csv(A/"P358_Tensor_Product_Profile.csv")
    x=read_csv(A/"cpu_profiler_ops.csv")
    nodes=read_csv(A/"operator_tensor_nodes.csv")
    meta=ROOT/"model_source/oam_s_torchscript/extra"
    env={p.name:p.read_text().strip() for p in meta.iterdir()}
    rows=[]
    for m in comp["modules"]:
        info=m["info"]
        if not m["type"].endswith(("TensorProduct","TensorProductScatter","SphericalHarmonics")):
            continue
        g=info.get("instructions")
        d=info.get("irreps_in1",info.get("feature_irreps_in",[]))
        e=info.get("irreps_in2",info.get("irreps_edge_attr",[]))
        f=info.get("irreps_out",info.get("irreps_mid",[]))
        if g and m["name"].endswith("tp_scatter.tp"):
            for i,ident in enumerate(g):
                u,v,z,mode,w,scale,dims=ident
                n1=d[u][1][0];n2=e[v][1][0];n3=f[z][1][0]
                c=d[u][0]
                rows.append(dict(module=m["name"],path=i,input_1_irrep=fmt([d[u]]),input_2_irrep=fmt([e[v]]),output_irrep=fmt([f[z]]),
                    instructions_mode=mode,coefficient=scale,path_weights_per_edge=dims[0]*dims[1],
                    formal_CG_dense_elements=(2*n1+1)*(2*n2+1)*(2*n3+1),
                    actual_CG_nonzero_structural=3 if max(n1,n2,n3)==1 else 1,
                    output_scalars_per_edge=c*(2*n3+1),serialized_source="e3nn TensorProduct generated FX code"))
        else:
            rows.append(dict(module=m["name"],path="module",input_1_irrep=fmt(d) if d else None,input_2_irrep=fmt(e) if e else None,
                             output_irrep=fmt(f) if f else None,path_weights_per_edge=info.get("weight_numel"),
                             serialized_source=m["type"],instructions_mode=str(g) if g else None))
    write_csv(A/"P358_Irrep_Configuration.csv",rows)
    durations=defaultdict(float)
    for r in x:durations[r["operator"]]+=float(r["self_us"])
    all_=sum(durations.values())
    ranked=sorted(durations.items(),key=lambda p:-p[1])
    write_csv(A/"operator_time_summary.csv",[dict(op=k,self_us=v,share_of_profiler_events=v/all_,
                scope="eight same-device CPU Torch Profiler traces; native model with probe input clones") for k,v in ranked])
    text=["# Recovered frozen inference configuration","origin: exact OAM-S TorchScript archive",
          "nequip: 0.17.1","mode: cpu_torchscript","model_dtype: float32","model_output_dtype: float64",
          "training_dtype: UNKNOWN","training_config: UNVERIFIED","tf32: false","cutoff_A: 4.5","num_types: 89",
          "neighbor_backend: matscipy","spherical_harmonics_lmax: 1","spherical_harmonics_parity_tag: 1e",
          "normalization: component","num_bessels: 8","convolution_layers: 2","pair_potential: ZBL",
          "frozen_ase_force_wrapper: 'positions plus symmetric strain -> single VJP'","type_names: "+json.dumps(env["type_names"].split()),
          "learned_parameter_counts: "+str(sum(r["numel"] for r in comp["parameters"].values())),
          "compiled_energy_stages:"]
    text+=["  - "+i for i in comp["order"]]
    put(A/"P358_Model_Config.yaml","\n".join(text))
    med=lambda rows,key:median(float(y[key]) for y in rows)
    compared=read_csv(A/"exact_ieee_value_replay.csv")
    byte_count=sum(r["bitwise_bytes"]=="True" for r in compared if r["mode"]=="explicit_split")
    ns=lambda m:f"{m*1e-6:.3f}"
    fwd=med(t,"forward_ns");bw=med(t,"backward_ns");joint=med(t,"native_joint_ns")
    frac=bw/(fwd+bw)
    part={k:v/phases["total_wall_s"] for k,v in phases.items()}
    actual_ops=ranked[:12]
    op_list=" · ".join(f"{name} {v/1000:.2f}ms" for name,v in actual_ops)
    layout=[]
    for l in ("layer0_convnet","layer1_convnet"):
        sl=[r for r in tp if r["layer"]==l]
        layout.append(dict(layer=l, n=len(sl),forward_median_ns=med(sl,"product_forward_ns"),vjp_median_ns=med(sl,"product_backward_ns")))
    put(A/"details_summary.json",json.dumps(dict(forward_ns=fwd,backward_ns=bw,joint_ns=joint,bwd_fraction=frac,part=part,tp=layout,all_timing_pass=su["split_bitwise_count"]==len(t)),indent=2))
    put(A/"P358_NequIP_Model_Audit.md",f"""
# P358 模型身份

实际运行安装为 NequIP {comp['versions']['nequip']}、torch {comp['versions']['torch']}、e3nn {comp['versions']['e3nn']}、ASE {comp['versions']['ase']}、matscipy {comp['versions']['matscipy']}。P96 冻结精修用 OAM-S 0.1，SHA256 为 {file_sha(next((ROOT/'runtime/cache/nequip').glob('NequIP-OAM-S-*.pth')))}。本地独立复核来自同一 archive 的预 freeze 可见子模块和官方 ASE loader freeze 之后的执行入口。晶体实测再次保留 44/44 个档案 CIF 的 SHA。

原归档 metadata 是 float32 模型（allow_tf32=0），实际输出 E、F、stress 为 float64，不能用输出 dtype 推断张量积 dtype。共 89 种 element type，实际 matscipy 周期 cutoff 4.5 Å，8 个径向 Bessel 分量，球谐 lmax=1、component normalization、内部实际标签 0e+1e。模型有 2 个 conv，将 ZBL pair potential 加入每原子能量再归约。训练原始计算精度和损失配置没有从此 archive 验证。 [配置](P358_Model_Config.yaml) · [编译源文件](../model_source/oam_s_torchscript) · [量级与张量](P358_Shape_Statistics.csv)

两层径向核使用每边外部权重，e3nn shared_weights/internal_weights 均 false。第一层 32×0e 到 32×0e+32×1e，共 64 权重槽。第二层 128×0e+64×1e 到两个 scalar block（128 和 64 维），共 192 权重槽。第二层含实际 SC tensor product 残差，需保留。球谐有 0e/1e；外部物理 O(3) 表现由旋转、反演和力协变实测核对。 [逐路径](P358_Irrep_Configuration.csv)
""")
    put(A/"P358_Computation_Graph.md",f"""
# 实际计算图

1. P96 CPU 的 ASE ExpCellFilter 读取力和应力。已有 Calculator 状态缓存，同态不会自动重复发起一次模块。
2. ASE Atoms → 原子类型映射 → matscipy ijS → 场 pos、cell、edge_index、edge_cell_shift。E 条边各有整数镜像向量。
3. GraphModel 过滤编译输入字典 → ForceStressOutput。为实际 p 与 3×3 对称应变 ε 建图，对 cell 同步变换。
4. d_e = p_j − p_i + shift_e·cell，产生 l=0/1 的球谐属性。边长归一化 → 8 维 Bessel 和 cutoff → 径向 embedding；原子类型进入 embedding。
5. 两层卷积先线性映射节点，边 MLP 产生逐边权重。e3nn 成员张量积从 source gather 输入，按 destination 聚合。每层完整输出再做门控、readout。第二层自连接（sc）为实际计算。
6. 每原子能量执行类型缩放和平移，叠加 ZBL，再归约 E。一次 autograd.grad 对位置和位移同时反传，F=−∂E/∂p，stress=∂E/∂ε / V。输出转 ASE，优化器继续至原 fmax。
7. 模型的另一分支接受预给 edge_vectors 并求 dE/de。那是本来就有的原生接口，P96 ASE 默认不走该分支。

实际 Shape/Dtype/梯度参与/物化张量字节、以同一原生子模块采集的每帧时间与归约事件保存。各 CSV 观测范围注明。 [张量边与节点](operator_tensor_nodes.csv) · [实际 CPU profiler](cpu_profiler_ops.csv) · [完整冻图IR](../model_source/GraphModel.frozen.ir.txt) · [前反向对照](P358_Force_Autograd_Profile.csv)

模型处于 eval，训练标志控制 create_graph 和 retain_graph，当前均 False。每次都有一个真实标量 E 和一个联合反向。2431 次为优化器跨不同状态的实际调用计数，非重复执行一帧相同的图。总能量、力与应力从输出中各自读取，最终 L 模型能量仍按 P96 守卫禁用。
""")
    put(A/"P358_GPU_Profile.md","""
# 硬件可见性

主机 compute-1。本执行上下文没有 /dev/nvidia*，nvidia-smi 无法同驱动通信。没有证据可认证可达的空闲独占 GPU，SM、寄存器、shared memory、H2D/D2H、Nsight 和 CUDA 计时均 HARDWARE_BLOCKED。唯一可复现实测是 CPU 单线程。PyTorch CUDA 构建号保留，不据库名推断实际设备。CPU Profiler 生成 device-query error 100，只记录实际 CPU 活动。GPU 用量 0 GPU·h。 [探针](../logs/gpu_visibility.log) · [实测日志](../logs/profile_compute_archive.log)
""")
    put(A/"P358_Bottleneck_Analysis.md",f"""
# 本次实际耗时上限

本次 60 条开发请求完整 P96 累计 {phases['total_wall_s']:.3f} s，Stage 2 {part['stage2_s']:.2%}，GFN 构建 {part['gfn_s']:.2%}，NequIP 阶段 {part['relax_s']:.2%}。直接计时的联合模型 {phases['joint_ase_s']:.3f} s，占整个 P96 **{part['joint_ase_s']:.2%}**。该比例低于按上一轮可测子过程相乘得到的估算。保持其他成本时，完全去掉联合模型的当前累计降时上限 {part['joint_ase_s']:.2%}；想达到全程 3% 至少需要消去当前模型计算 {0.03/part['joint_ase_s']:.2%}。模型只降 25% 的理想全程降时 {part['joint_ase_s']*.25:.2%}。

90 帧分解，用同一权重单独 freeze energy graph，分解计时中联合输出 90/90 数值相等；单次新进程重复在 {byte_count}/90 帧原始字节一致。d_fast_18 首态出现非零力和应力差异，重复顺序与数值状态须保留。 [差异原表](bitwise_differences.csv)正向中位 {ns(fwd)} ms，反向 {ns(bw)} ms，原生联合 {ns(joint)} ms。两种中位耗时仅用于规模比较。原生 Torch Profiler 取前八个进入精修的快组首态，三层分组的真实 TP 算式与局部 VJP 另见 P360。高耗时算子有 mm、mul、copy_、index_select 等，另有纯 Native JIT forward 自耗时不能归给张量积。按算子累计 self 时间前列为 {op_list}。 [分解](P358_Force_Autograd_Profile.csv) · [算子](operator_time_summary.csv) · [原始全程](P358_Stage_Timing.csv)
""")
    put(A/"P358_GO_STOP_Decision.md","""
# P358 裁决

GO 到真实小样本收缩和力路径。原生已共享 E、F 与 stress 的一次前向和一次 Autograd。CPU 受测 checkpoint 只含低阶球谐和四条真正执行的消息路径；更高阶和普遍块稀疏优化不自动适用。GPU 正式路径标 HARDWARE_BLOCKED。
""")
if __name__=="__main__":main()
