from common import R,A,B,PRE,OLD,rows,out,md,sh
from statistics import median
from collections import Counter
import math,shutil

stage=rows(PRE/"P314_p96_source_and_runtime_audit/P314_Stage_Summary.csv")
denom=float(next(r["total_s"] for r in stage if r["stage"]=="p96_total"))
agg={r["stage"]:float(r["total_s"]) for r in stage}
history=rows(B/"P344_Gradient_Cost_Analysis.csv")
h=[r for r in history if r["called"]=="True"]
live=rows(B/"P344_Live_FG_Reconciliation.csv")
assert all(x["same_original_x"]==x["same_original_f"]==x["same_historical_count"]=="True" for x in live),live
profile=rows(B/"P344_Finite_Difference_Analysis.csv")
rt=sum(int(x["total_ns"]) for x in live)
ft=sum(int(x["fd_total_ns"]) for x in live)
estimate=ft/rt*agg["lbfgsb"]
head=[]
for label,t,source in [
    ("historical_GFN_target",agg["gfnff_target"],"P314 inclusive"),
    ("historical_native_NBF_helper",agg["gfnff_native_from_nbf"],"P314, nested in target"),
    ("historical_NBF_python",agg["nbf_build"],"P314, nested in target"),
    ("historical_Stage2",agg["lbfgsb"],"P314 inclusive"),
    ("FD_total_estimated",estimate,"6 instrumented Stage2 samples fraction × P314"),
    ("F_cost_reduction_ceiling",agg["objective"],"P314 all F evaluations, includes perturb and base"),
    ("historical_Nequip",agg["nequip_relax"],"P314")]:
    f=t/denom
    head.append(dict(stage=label,time_s=t,share=f,source=source,local_2=1/(1-f+f/2),local_5=1/(1-f+f/5),
                 local_10=1/(1-f+f/10),remove=1/(1-f)))
out(B/"P344_Amdahl_Analysis.csv",head)
vendor=rows(A/"P343_Vendor_Singlepoint_Final.csv")
gv=max(float(r["absolute_error"]) for r in vendor if r.get("absolute_error"))
md(A/"P343_Vendor_Probe_Summary.md",f"""
# CPU 实测

3 份真实周期 CIF，各 3 个随机方向、3 个中心差分步长。27 条方向记录最大绝对残差 {gv:.4g} Eh/Bohr。重复初始能量和梯度逐组核对。首次尝试将只适用于 from_nbf 的 parametrisation 传给坐标构造器，3 个异常及原日志保留；修订后的独立坐标原生接口按其 stock 参数执行，未触及冻结 legacy86_overlay 的拓扑调用，也没有替换 P96 目标。 [逐方向](P343_Vendor_Singlepoint_Final.csv) · [失败目录](vendor/)
""")
total=sum(int(x["nfev"]) for x in h);base=sum(int(x["base_f"]) for x in h)
fd=total-base
memo=sum(int(x["exact_memo_hits_p338"]) for x in h)
num_lines=[]
for key in dict.fromkeys(r["policy"] for r in profile):
    zz=[x for x in profile if x["policy"]==key]
    ee=median(float(x["relative_l2"]) for x in zz if x["relative_l2"])
    n=sum(int(x["num_f"]) for x in zz)
    cost=f'{median(float(x["wall_ns"]) for x in zz)/1e6:.3f}' if key!="longdouble_half" else "未测（预计算）"
    num_lines.append(f"| {key} | {n} | {ee:.4g} | {cost} |")
vendor_median=median(float(r["joint_s"]) for r in vendor)
split=Counter(r["task"] for r in h)
stage84=rows(PRE/"P314_p96_source_and_runtime_audit/P314_Endpoint_Profile.csv")
sizes=Counter(r["stratum"] for r in stage84)
md(B/"P344_Bottleneck_Attribution.md",f"""
# P344 真实调用和成本归因

**{total:,} 次 Stage2 标量目标 = {base:,} 次梯度基点 + {fd:,} 次差分扰动。** 18 个进入 L-BFGS-B 的 P338 请求逐结构满足 F=(d+1)×FG，其中 {sum(int(x["line_search_fg"]) for x in h):,} 次 FG 是线搜索试探，{sum(int(x["fd_under_linesearch"]) for x in h):,} 次扰动发生在线搜索梯度内。二者嵌套，不能相加归因。{memo} 次同 x 可被历史精确缓存命中。余下 {fd-memo:,} 不能当成已证明可安全跳过的调用。原始终止 {dict(split)}；样本未见实际异常线搜索终止，不能据此断言内部没有任何退回。

六条固定 CPU 轨迹在真正 approx_derivative 边界捕获扰动 {sum(int(x["fd_calls"]) for x in live):,} 和基点 {sum(int(x["base_calls"]) for x in live):,}，最终 x、f、调用数逐条一致。在这些带插桩的任务中差分包含 {ft/rt:.2%} 的 Stage2 时间（含差分包装及 F 内部），不会将该子集当成全量成本；先前 84 条实测 Stage2 占 P96 {agg["lbfgsb"]/denom:.2%}。重复拓扑目标构建和 CPU NequIP 分开，GFN vendor 的唯一一次每结构初始化是真实 Stage1 开销。复用的 84 个端点按原快慢和失败固定分层 {dict(sizes)}；历史真超时作为上一轮独立失败证据保留。 [梯度真实复核](P344_Live_FG_Reconciliation.csv) · [历史超时]({OLD}/P338_d01_p6_fair_comparison/P338_Failure_Analysis.md)

### 数值差分和已有解析梯度

36 个真实起点和终点。相对误差与 longdouble 四阶或盒边单边参考比较，P6 dot/LJ 参考遵循同数学支，未假定目标位级相同。长精度差分仍有尺度误差。耗时仅本机当前重复探针，方向支路记录另列。

| 方法 | 扰动 F | 中位相对 L2 | 中位单次 ms |
|---|---:|---:|---:|
"""+ "\n".join(num_lines)+f"""

真实联合 GFN 的 singlepoint 调用中位 {vendor_median*1e3:.3f} ms，独立 energy-only 与 gradient-only 在公开绑定中不可分别定时。P96 中这两项均未进入 Stage2。15 次 Stage2 重优化在同一盒及原 L-BFGS-B 收敛配置下比较 F、步数、时间和终态几何。差分误差低不自动意味着求解路径或后续 CIF 完全一致。

[P344 单次剖析](P344_Objective_Function_Profile.csv) · [重优化](P344_Reoptimization.csv) · [Amdahl](P344_Amdahl_Analysis.csv) · [实测 GFN 接口](../P343_gfnff_source_audit/P343_Vendor_Singlepoint_Final.csv)
""")
md(B/"P344_GO_STOP_Decision.md","""
# P344 裁决

GO 到定向首检。优先区分便宜却浮点轨迹保持的 reducer、梯度误差可观察性，以及已能用 P6 解析解掉的求导成本。系统候选必须相对 P6 和 D01 验证增量。有限差分和线搜索计算强嵌套，应从减少扰动、减少全梯度、降低每 F 成本或一次性初始化分别研究。P6 和多步 FD 局部数值更准并不能独立解决晶体端点及成本合同。不将有住址的 Fortran 黑盒补写成可用的新能量接口。
""".replace("有住址的","当前已封装的"))
