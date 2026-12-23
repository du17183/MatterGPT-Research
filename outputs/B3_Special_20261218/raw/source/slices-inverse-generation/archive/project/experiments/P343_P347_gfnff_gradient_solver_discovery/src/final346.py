"""Per-direction artifacts and measured pilot summaries for P346."""
from collections import Counter,defaultdict
from statistics import median
from pathlib import Path
import numpy as np
from common import D,C,R,OLD,A,B,PRE,rows,out,md,sh,jd,bootstrap
from report338 import compatibility

def inspect_endpoint():
    jobs=jd(R/"manifests/p346_endpoint_roster.json")
    arms=("B0","D01","P6_path","P6_joint","Euler","D01_Euler")
    d=[]
    ge=[]
    clock={}
    for r in jobs:
        key=r["case_id"]
        base=D/"N01_endpoint/cases"/key
        files={a:jd(base/a/"receipt.json") for a in arms}
        nat=files["B0"]
        for a,v in files.items():
            c=(v.get("optimizer") or [{}])[-1]
            if v.get("cif"):assert sh(Path(v["cif"]))==v["cif_sha"]
            counts=dict(actual_euler_native_f=v.get("euler_native_f",0),actual_euler_gradients=v.get("euler_gradients",0),
                         euler_guard_fallback=v.get("euler_guard_fallback",0))
            result=v.get("result") or {}
            pp=result.get("diagnostics",{}).get("phase_seconds",{})
            vals=dict(case_id=key,stratum=r["stratum"],arm=a,status=v["status"],wall_s=v["wall_s"],cpu_s=v.get("cpu_s"),
               rss_peak=v.get("rss_peak"),cif=v.get("cif"),cif_sha=v.get("cif_sha"),gfn_s=pp.get("get_inner_p_target"),relax_s=pp.get("relax"),
               force_calls=v.get("force_calls"),**c,**counts)
            clock[key,a]=vals
            d.append(vals)
            ge.append(dict(case_id=key,stratum=r["stratum"],arm=a,source="actual_P346_complete",**compatibility(v,nat)))
    p=[]
    for a,b in (("Euler","B0"),("D01_Euler","D01"),("D01_Euler","P6_path"),("D01_Euler","P6_joint"),("D01","P6_path"),("D01","B0")):
        x=[clock[r["case_id"],a] for r in jobs]
        y=[clock[r["case_id"],b] for r in jobs]
        z=bootstrap([r["wall_s"] for r in x],[r["wall_s"] for r in y],[r["stratum"] for r in x])
        pa=sum(r["status"]=="UNIQUE_CIF" for r in x);pb=sum(r["status"]=="UNIQUE_CIF" for r in y)
        p.append(dict(id="N01",candidate=a,baseline=b,paired_n=len(jobs),candidate_total_s=sum(r["wall_s"] for r in x),
            baseline_total_s=sum(r["wall_s"] for r in y),candidate_success=pa,control_success=pb,
            candidate_cost_per_success_s=sum(r["wall_s"] for r in x)/pa if pa else None,
            baseline_cost_per_success_s=sum(r["wall_s"] for r in y)/pb if pb else None,
            candidate_p95=float(np.quantile([r["wall_s"] for r in x],.95)),
            baseline_p95=float(np.quantile([r["wall_s"] for r in y],.95)),**z))
    out(D/"P346_N01_Endpoint_Timing.csv",d)
    out(D/"P346_Paired_Effects.csv",p)
    out(D/"P346_N01_Endpoint_Quality.csv",ge)
    return d,p,ge

def field(x,r):
    return [float(q[x]) for q in r if q.get(x) not in (None,"")]
def total(x,r):
    return sum(field(x,r))
def max_v(x,r):
    return max(field(x,r),default=0.)
def med_v(x,r):
    z=field(x,r)
    return median(z) if z else None
def pct(v):return f"{100*float(v):.2f}%"
def fmt_result(r):return f'{pct(r["reduction"])}（95% CI {pct(r["lo"])} 至 {pct(r["hi"])}）'
def main():
    raw=rows(D/"P346_Raw_Numerical_Checks.csv")
    all_generic=rows(D/"P346_Common_Baselines.csv")
    registry=rows(C/"P345_20_Directions_Registry.csv")
    if len(raw)!=240 or any(x.get("runtime_error") for x in raw):raise ValueError("Incomplete CPU directions")
    ep,paired,geom=inspect_endpoint()
    b=next(r for r in paired if r["candidate"]=="D01_Euler" and r["baseline"]=="D01")
    p6=next(r for r in paired if r["candidate"]=="D01_Euler" and r["baseline"]=="P6_path")
    stringent=lambda a:[r for r in geom if r["arm"]==a and not all(r[k] for k in ("same_status","same_x_end","same_cif_sha","same_geometry_diagnostics","same_nequip_last"))]
    failures=stringent("D01_Euler")
    eqs=stringent("Euler")
    d01n=sum(int(r.get("nfev") or 0) for r in ep if r["arm"]=="D01")
    newf=sum(r["actual_euler_native_f"] for r in ep if r["arm"]=="D01_Euler")
    p6b=stringent("P6_joint")
    if not failures and b["reduction"]>=.1 and b["lo"]>0:
        raise RuntimeError("Pilot unexpectedly cleared speed and quality gate, review independent deployment")
    groups={k:[r for r in raw if r["id"]==k] for k in {z["id"] for z in raw}}
    ad=rows(D/"P346_P6_Autodiff_Control.csv")
    bound=rows(D/"P346_N09_Boundary_Diagnostic.csv")
    raw_reference=rows(OLD/"P338_d01_p6_fair_comparison/P338_Geometry_Consistency.csv")
    selected={x["case_id"] for x in raw}
    baseline_endpoint=[x for x in raw_reference if x["case_id"] in selected and x["regime"]=="cold" and x["arm"] in ("B0","B1","B2")]
    stats=[
       ("STOP",f"局部 12/12 通过。D01+Euler 与 D01 完整耗时降 {fmt_result(b)}，对 P6 路径 {fmt_result(p6)}。严格身份有 {len(failures)}/6 条不等价，纯 Euler 有 {len(eqs)}/6 条不等价。实际 F 评价 {newf:,} 对 D01 {d01n:,}，每梯度减少一次扰动会被不同迭代路径抵消。P6 joint 也有 {len(p6b)}/6 条严格不等价。"),
       ("ENGINEERING_ONLY","逐项差分在原始目标的光滑支局部可比。P6 直接解析更便宜，且已知两者 FP 累加轨迹不同；没有独立端到端增量。"),
       ("STOP","同一请求历史割线未能预测下一真实梯度；无收缩或继续替换理由。"),
       ("ENGINEERING_ONLY","边界符号探针给出可筛选轴，但其验证需已经付费的高精度参考。不可用本次经验界跳过真实梯度，完整投影梯度护栏沿旧。"),
       ("STOP","6 个随机方向、3 个状态种子未达到梯度精度，保留全部失败。"),
       ("STOP","已有前向尺度法与曲率参照相比，本方法要额外执行梯度，原始差分成本没有下降。"),
       ("ENGINEERING_ONLY","补偿求和在相同物理导数下达到误差门，已有 P6 的强解析与 CPU AD 仍是强对照。没有便宜求值执行优势。"),
       ("STOP","固定支内 complex-step 可测，但要逐轴复数调用，比 P6 一次解析明显昂贵。原目标的 abs、边筛选不可整体复步。"),
       ("ENGINEERING_ONLY",f"现实首检需修正的轴 {int(total('corrected_axes',groups['N09']))}，此处与 P6 joint 完全重叠。另在实际 segment 上合成 {sum(r['status']=='ACTUAL_TAPE_SYNTHESIZED_BOUNDARY' for r in bound)} 个 cutoff 根诊断，只检验分支，不作出现率。"),
       ("ENGINEERING_ONLY","区间诊断守住原投影停止，但区间依赖离线参考，未证明可省下一次实际工作。"),
       ("STOP",f"根据正部分和判断 Armijo，在真实轨迹的试探构造中误拒 {int(total('false_rejects',groups['N11']))} 次。原目标与 P6 重写的比较边界不能互换。"),
       ("ENGINEERING_ONLY","同一参数家族的 LJ 切点能用二次式定位，端点曲线的证书不自动缩短任一数值迭代。"),
       ("STOP","带 Schur 的有界试探未普遍改善对角强对照，且要完整局部 Hessian。已有 P6/SCIPY 结果单列。"),
       ("STOP","实际测试没有新的不可靠曲率条目可过滤。新增梯度核对成本，无硬证据支持替代 secant 更新。"),
       ("INCONCLUSIVE","少量真实过渡允许测试二次 trial，不能以若干不更差 F 带过总步数和 CIF 效果。现有 strong-Wolfe 不可直接换入口。"),
       ("STOP","目标平移没有改变有限差分的基本信息量，且不能不经转换直接使用原相对 f 停止分母。"),
       ("STOP",f"局部方向差超过门。还需嵌入真正的 SciPy 線搜索源码，这点未实现。开发病例名义最大 F 降幅 {pct(max_v('nominal_F_upper_saved',groups['N17']))}，上界不含开销。"),
       ("STOP","残差支撑的重叠让贪婪分色所用颜色数等于实际维度；未执行缺少机制依据的彩色梯度或优化。"),
       ("ENGINEERING_ONLY","二次幂坐标往返核对，保持原像时没有改变差分原工作量。完整二进制阻尼求解没有独立收益证据。"),
       ("IMPLEMENTATION_BLOCKED","实际盒生成出剪切后反映射越界的见证。通用剪切需要耦合线性不等式，冻结 L-BFGS-B 盒不能直接表达。")
    ]
    comparisons=[]
    checks=[]
    perf=[]
    quality=[]
    for rr,(decision,claim) in zip(registry,stats,strict=True):
        k=rr["id"];d=D/k;d.mkdir(exist_ok=True)
        observations=groups[k]
        class_refs=[dict(scope="actual_same_point",**r) for r in all_generic]
        if k in ("N02","N07","N08","N09"):
            class_refs.extend(dict(scope="actual_historical_P6_CPU_AD",**q) for q in ad)
        out(d/"Baseline_Results.csv",class_refs)
        out(d/"Correctness.csv",observations)
        out(d/"Performance_Results.csv",[dict(scope="minimal_mechanism_probe",**r) for r in observations]+
             ([dict(scope="complete_P96",**r) for r in ep] if k=="N01" else []))
        qq=[dict(id=k,source="P338 historical baseline only",**q) for q in baseline_endpoint]
        if k=="N01":qq.extend(dict(id=k,**q) for q in geom)
        else:qq.append(dict(id=k,source="P346 candidate",candidate_status="NOT_RUN_COMPLETE_P96",reason=claim))
        out(d/"Geometry_Quality.csv",qq)
        md(d/"Algorithm.md",f'# {k} {rr["name"]}\n\n{rr["core_hypothesis"]}。{rr["formula"]}。每次复杂度 {rr["complexity"]}。 [冻结定义](../../P345_twenty_algorithm_directions/P345_20_Algorithm_Definitions.md)')
        md(d/"Implementation.md",f'# 实现\n\n独立对应函数为 probes346.py 的 case{k[1:]}。真实 P338 目标和盒，P6 解析、D01 以及原生和长精度基线。批验 6 个结构的起点与终点。{rr["test"]}。 [源码](../../src/probes346.py)')
        md(d/"Failure_Analysis.md",f"# 观测和失败\n\n{claim}\n\n六个真实结构及其不同状态；12 个点不是独立的 12 个结构。尚未达到端点验证的臂在几何表标明确切阶段。")
        mm=med_v("wall_ns",observations)/1e6
        md(d/"Compute_Cost.md",f"# 计算账\n\n局部实测中位 {mm:.4g} ms，实测 CPU 合计 {total('cpu_ns',observations)/1e9:.4g} s。进程峰值 {int(max_v('peak_kib',observations))} KiB；GPU 0。计时范围与其它方向不同，禁止横向只比较微基准。")
        md(d/"GO_STOP_Decision.md",f"# 裁决\n\n**{decision}**。{claim}")
        comparisons.append(dict(**rr,status=decision,independent_structures=6,local_rows=len(observations),
             numerical_pass=sum(x["passes"]=="True" for x in observations),blocked_rows=sum(bool(x["blocked"]) for x in observations),
             local_p50_ms=mm,local_p95_ms=float(np.quantile(field("wall_ns",observations),.95))/1e6,
             complete_p96="36 runs, 6 structures" if k=="N01" else "NOT_RUN_AFTER_LOCAL_GATE",finding=claim))
        checks+=observations
        perf+=[dict(scope="local Measured",**q) for q in observations]
        if k=="N01":perf += [dict(id=k,scope="complete P96",**q) for q in ep]
        quality+=qq
    out(D/"P346_20_Directions_Comparison.csv",comparisons)
    out(D/"P346_Correctness_Results.csv",checks)
    out(D/"P346_Performance_Results.csv",perf)
    out(D/"P346_Geometry_Quality.csv",quality)
    logs=Counter(v["status"] for v in comparisons)
    print(logs,b,p6,"strict failures",len(failures),flush=True)
if __name__=="__main__":main()
