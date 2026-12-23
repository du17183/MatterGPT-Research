"""Seal measured P314 and P315 evidence before opening candidate registration."""
from audit_stage import R,A,B,read,table
from hashlib import sha256
from pathlib import Path
import csv,json

s=read(A/"profile_receipt.json")
inter=read(B/"intervention_receipt.json")
summ={r["stage"]:r for r in s["stage_summary"]}
def sec(k):return float(summ[k]["total_s"])
def pc(k):return f"{summ[k]['share']:.2%}"
def group(r):
    return {k:round(x,6) if isinstance(x,float) else x for k,x in r.items()}
def put(n,text):(B/n).write_text(text.strip()+"\n")
with (A/"P314_Endpoint_Profile.csv").open() as f:
    data=list(csv.DictReader(f))
from audit_stage import csv_write
csv_write(B/"P315_Quality_Cost_Tradeoff.csv",[
    dict(case_id=r["case_id"],stratum=r["stratum"],status=r["status"],cif_sha_equal=r["byte_match"],
      elapsed_s=r["elapsed_s"],relax_converged=r["converged"],objective_calls=r["objective_calls"],nit=r["opt_nit"],
      expected_status=r["expected_status"],reason=r["geometry_reason"]) for r in data])
put("P315_Top3_Bottlenecks.md",f"""
# Top 3 现场热点

以下按 84 个分层真实请求的单任务 wall 相加计量，父子阶段不重复累加。总和 {s['total_wall_s']:.3f} 秒。61 个成功 CIF 的 SHA 与冻存一致。快速、慢速、失败三层都保留。

1. **L-BFGS-B {pc('lbfgsb')}。** {summ['objective']['calls']:,} 次真实目标调用。重复树坐标耗时 {sec('tree_coordinates'):.2f} 秒，占整批 {pc('tree_coordinates')}。由于差分，约束和路径对同一候选的每次评估重复使用。主要强对照是冻结 L-BFGS-B 与 P6 向量/解析版本，对照浮点顺序、收敛和最终身份。[SciPy L-BFGS-B](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.fmin_l_bfgs_b.html) · [P6 工程结论](../../../../experiments/20261121_compute-1_sli2cry_p6/README.md)。
2. **GFN-FF 目标 {pc('gfnff_target')}。** 原生 C/Fortran from_nbf 单独占 {pc('gfnff_native_from_nbf')}，Python NBF 构造只占 {pc('nbf_build')}。需区分有限超胞组成的全局电荷、配位与中心目标的局部组装。建议强对照用原 NBF 精确相同的 FIFO、按索引重构和 vendor PBC 接口，边身份不足或参数漂移即视为质量风险。[GFN-FF 方法](https://doi.org/10.1002/anie.202004239) · [vendor 方法](https://github.com/pprcht/gfnff) · [SLICES 原文](https://www.nature.com/articles/s41467-023-42870-7)。
3. **NequIP 精修 {pc('nequip_relax')}。** {summ['nequip_calculator']['calls']:,} 次计算器调用，占全批 {pc('nequip_calculator')}。ASE 优化和 RMS/应力控制同势下比较，改步长、换力场或省掉力评估的终态风险须单列。[NequIP](https://arxiv.org/abs/2101.03164) · [ASE Optimizers](https://wiki.fysik.dtu.dk/ase/ase/optimize.html)。

旧 P107/P313 的端到端和新 P96 的分层 CPU 同时存在。该样本用于找 P96 内部头部开销，P96 在整个生成→属性→D4 的比例受并发、分母和机器影响，尚无同一 live 队列的全分解。本轮不外推到整个高通量系统。

[B1 逐组记录](../P314_p96_source_and_runtime_audit/P314_Stage_Timing.csv) · [Amdahl](P315_Amdahl_Analysis.csv) · [干预](P315_Bottleneck_Intervention.csv)。
""")
put("P315_Optimization_Headroom.md",f"""
# 干预和优化上界

`S=(1-f+f/s)^(-1)`。每项 2、5、10 倍及全消除的理论结果见 CSV。实际输入固定的三类干预仅用于上限辨识，跳过求解的版本不会成为生产输出。只有输入连同原配置一致才可以用原来的 tape 值执行诊断。候选优化的最终端点另跑。

{table([group(r) for r in inter["summary"]],[("stage","阶段"),("arm","干预"),("n","重复计时"),("mean","均值 s"),("p50","P50 s"),("p95","P95 s")])}

异常数 {len(inter["failures"])}，详见干预收据。GFN-FF 解析或 graph solve 只能解释低个位数成本，稀疏 solve 和 CIF 写入均不应作为主攻。树坐标纯规则、重复量极大，适合比对浮点顺序、确定性与完整 P96 端点。原生 force 仅占部分 Stage 3，单次微基准不能替代完整优化迭代改善。

[原公式](https://doi.org/10.1145/1465482.1465560) · [原始干预](P315_Bottleneck_Intervention.csv) · [干预收据](intervention_receipt.json)。
""")
put("P315_GO_STOP_Decision.md","""
# P315 GO

三类现场热点与真实重复调用已定位。继续封存 P316，只为目标构造、有限差分目标评估和精修执行提出候选。普通图矩阵重算、拒绝难例和历史 P6–P8 的梯度替换或曲率逃逸不重开。P96 和输出阈值保持原样。
""")
files=[A/"profile_receipt.json",A/"P314_Stage_Timing.csv",A/"P314_Endpoint_Profile.csv",
 (B/"P315_Amdahl_Analysis.csv"),B/"P315_Bottleneck_Intervention.csv",B/"intervention_receipt.json",
 B/"P315_Top3_Bottlenecks.md",B/"P315_GO_STOP_Decision.md"]
(R/"manifests/bottleneck_gate.sha256").write_text("".join(
    f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(R)}\n" for p in files))
print("P315 completed, evidence sealed",len(files))
