from common import C,B,A,R,PRE,OLD,rows,out,md,sh
import sys
# Frozen after the completed source/measurement gate. Each study has a different prediction to falsify.
SPEC=[
("Metric 射线 Euler 消元","compute one metric derivative from homogeneity of the actual P96 target","m·∇ₘF=2Σ w q(q−t)−6Σ active R; substitute one coordinate","O(r) reductions plus d−1 native probes","耐受误差；少一个 F 全量调用的上限","Higham|SLICES","P6 joint reuses factorization but does not remove a native FD axis by the physical identity"),
("逐残差消差","evaluate ΔF before summing residuals","Σ(R_i(x+h)−R_i(x))/h, P6-long-double reference","O(d·r)","共同目标下相对误差与时间","Gill|Higham","P337 D02 preserves F summation order, not contrast of losses"),
("历史割线梯度预测","predict the next gradient with a rank-one same-request secant model","ĝ₂=g₁+(g₁−g₀)(s₀ᵀs₁)/(s₀ᵀs₀)","O(d)","下一真实步梯度误差，不共享结构间 Hessian","Byrd|NW","P340 diagnosed curvature, no prospective secant replay"),
("有界轴符号筛选","skip bound-fixed dimensions only when sign is certified","at lo require g−ε>0, at hi require g+ε<0","O(d) plus witness","可冻结轴占比；误冻为零","Byrd|Gill","state-dependent bounds; no zero-column deletion D08"),
("成组随机方向梯度","test random directions as a low-evaluation proposal","ĝ = mean d y yᵀg for unit signed y","O(k·costF)","实际保真与跨随机方向方差","Spall|Gill","different from P337 D05, which evaluates exact axis probes in a batch"),
("分支裕量约束自适应步长","choose forward h by truncation/noise estimate then bound check","h≈sqrt(2u·|F|/|F″|), clipped by shared admissible box and branch","O(d) ideal, curvature input separately charged","不调试高精度参考，不在未知支硬用","Gill|SciPy","uses explicit roundoff/truncation model, distinct from P344 fixed absolute/relative FD"),
("导数求和消差","sum analytical residual derivatives accurately before T transpose","math.fsum(Jᵢ·rᵢ) per coordinate, differential to existing BLAS","O(d·r)","P6 两尺度误差和数值和开销","Higham|SLICES","P337 D02 affects scalar objective, this tests derivative reductions"),
("固定分支复步","hold branches fixed and differentiate holomorphic operands","Im(F_branch(x+i h eᵢ))/h","O(d·r)","离散条件不能用复数比较；真实支处对照","Squire|Gill","not ordinary AD/P6; applies to held active branches only"),
("切点分支定向修正","apply native FD only to axes whose trial crosses a branch","g_i=g_i^P6 on observed stable branch, fallback native FD on changed branches","O(d·r) bound check plus selected probes","必须优于纯 P6 且保持原生状态","SciPy|SLICES","not P7 whole-request fallback or P6 all-gradient"),
("误差区间下的投影停机","certify that the raw native pgtol criterion holds across a gradient interval","max(|x−clip(x−(g±ε),l,u)|)","O(d) enclosure","保守证书可用率及假放行","Gill|Byrd","diagnostic of stop uncertainty, no solver tolerance relaxation"),
("非负残差 Armijo 下界","test premature rejection without fully evaluating positive loss terms","partial Σ nonnegative R > F₀+c₁αg₀ᵀp","O(r) worst case","真实试探不误拒；有无可截断的前缀","NW|Byrd","reduces work inside F rather than replaying cached geometry"),
("距离阈值事件根","partition a same-structure line segment by LJ cutoff event","solve fixed-cell ||a+t b||²=r_cut² in [0,1]","O(number of pairs)","真实步跨阈事件预测和执行占比","SLICES|NW","D04 removed pairs over bounded stencil; this predicts trajectory branch events"),
("耦合 Schur 盒内步","test metric/cocycle curvature coupling before using block Newton","solve PSD-clipped H via Schur then project original box","O(d³) probe","对角、全空间步和原目标验证","NW|Byrd","P6 diagonal omits off-block couplings"),
("割线误差拒收","refuse low signal curvature histories under derivative uncertainty","sᵀy > ∑|sᵢ|(εᵢ+ε_prevᵢ)","O(d) after gradient checks","用真实迭代，检测错拒或不提供增量","Byrd|NW","changes curvature admission, not settings or history reuse"),
("原生目标试探点二次预测","reuse one accepted direction's predicted minimum only for proposing new α","clip(−gᵀp/(pᵀBp),0,α_max)","O(d) plus frozen evaluation","与历史试探和原 Armijo gate对照","NW|Byrd","changes proposed α rather than FD interval or tolerance"),
("目标平移的终止映射","test exact f-offset recentering with original stopping reconstruction","F̃=F−b and stop with denominator max(1,|F̃_{k}+b|,|F̃_{k+1}+b|)","O(1)","可逆舍入与停机恢复","Higham|Byrd","changes f-origin, not P6's x scaling"),
("方向先验的延迟全梯度","evaluate only directional derivative for line-search trials; compute full g after acceptance","φ′(α) from bounded directional FD, reconstruct strong Wolfe test","O(2 C_F) per deferred FG versus O(d C_F)","守住真实方向判定并证明可替换 SciPy seam","NW|Byrd","line-search work class, not cached trials D06"),
("残差支撑度压缩门","test exact disjoint support occupancy before multi-column probes","support residual incidence; conflict if same residual depends on both columns","O(r d²) identification","实测密度过高即停止，不强行着色","CM|SciPy","P337 zero column only; distinct strict support test for simultaneous probes"),
("可逆二次幂变量变换","exact dyadic transform plus physical stop audit","x=s*y, s=2^k; map box, eps, and descent certificate to original x","O(d)","只在反变换保真且有条件改善上限时进入 solver","Higham|Byrd","P6 used real GN diagonal scaling without dyadic representation requirement"),
("周期变量基的整数剪切","test non-orthogonal cocycle chart and exact image of its bounds","z'=Uz integer unimodular; native box becomes l≤U⁻¹z'≤u","O(d²) + constraint check","剪切有利时仍须以盒闭合证书放行","SLICES|Byrd","not historical dense-path algebra or OAM translational D20"),
]
REF={
"Higham":"https://doi.org/10.1137/0914050","SLICES":"https://www.nature.com/articles/s41467-023-42870-7",
"Gill":"https://doi.org/10.1137/0904025","Byrd":"https://doi.org/10.1137/0916069",
"NW":"https://doi.org/10.1007/978-0-387-40065-5","Spall":"https://doi.org/10.1109/9.119632",
"Squire":"https://doi.org/10.1137/S003614459631241X","SciPy":"https://github.com/scipy/scipy/blob/v1.15.3/scipy/optimize/_numdiff.py",
"CM":"https://doi.org/10.1137/0604041"}
def main():
    assert (R/"manifests/p344_gate.sha256").exists()
    used=[dict(id=f"N{i+1:02d}",name=name,core_hypothesis=h,formula=f,complexity=c,test=t,
           related_work=l,dedup=d,strongest="Native 2point, D01 with native derivative, P6 joint, plus same-class high reference",
           risk="见定量门与原生端点合同",sample_requirement="6 个已冻结 Stage2 实际上下文×两状态；全程基线使用相同请求身份")
          for i,(name,h,f,c,t,l,d) in enumerate(SPEC)]
    out(C/"P345_20_Directions_Registry.csv",used)
    md(C/"P345_20_Algorithm_Definitions.md","# 算法定义\n\n"+"\n\n".join(f"## {a['id']} {a['name']}\n\n{a['core_hypothesis']}。{a['formula']}。复杂度 {a['complexity']}。判别量 {a['test']}。" for a in used))
    md(C/"P345_Literature_Novelty_Audit.md","# 文献去重\n\n查证 2026-12-08。数值方法先例与本地 P6、D01、P314–P337、P339、P341 对照并列。文献不是原创性的证明。\n\n"+"\n".join(f"- {x['id']} {x['dedup']}。 "+" · ".join(f"[{r}]({REF[r]})" for r in x["related_work"].split("|")) for x in used))
    out(C/"P345_Related_Work_Comparison.csv",[dict(id=x["id"],difference=x["dedup"],links=" ".join(REF[z] for z in x["related_work"].split("|"))) for x in used])
    out(C/"P345_Feasibility_Analysis.csv",[dict(id=x["id"],cpu=True,complexity=x["complexity"],scope=x["test"],reference=x["strongest"]) for x in used])
    md(C/"P345_Experiment_Protocols.md","""
# 首检协议

按 6 个快慢失败层的实际 Stage2 tape，每层从原 roster 只取两个已进求解器（首/尾），每结构固定 x0 和原生终点。还可用该 6 个请求实际过渡片段查验轨迹。真实原目标和盒、D01 历史精确优化、P6 analytic，以及 FP64 原生 2/3 point 与 longdouble 光滑分支共同参照。高精度值是方向参考，不能替换原生端点合同；尝试只跑 Stage2 要如实标注。最小梯度误差门为 relL2≤2e−4 且 cosine≥0.999999，沿用 P6；所有结构无错误放行，若结构规模不含合适状态则 DATA_BLOCKED 或未测。证书即使过数值门，也须相对适用强基线减少至少 30% 目标相关开销潜力或解释 10% 全程降时。不能根据低质量端点宣称加速。

N18 只做代理支撑压缩鉴定。P344 已测真实 arc 接近稠密；没有严格依赖证书时停止彩色差分。N11/N17 的线搜索是对真实类输入或不可变轨迹的回放门，不能从命中率直接宣称集成可行。每种失败保留逐行记录。

如果无超过强接口的候选，优先对数学特征较强的 N01 做边界完整的真实最小端点对照，决策取开发试跑和 95% 区间，禁止打开确认组。不会执行超过三项深度 full pipeline pilot。
""")
    md(C/"P345_GO_STOP_Decision.md","# P345 冻结\n\n20 项进入只读原型首检。高成本阶段只有数据给出明确收益才放行。注册在 P343/P344 SHA 之后。")
if __name__=="__main__":main()
