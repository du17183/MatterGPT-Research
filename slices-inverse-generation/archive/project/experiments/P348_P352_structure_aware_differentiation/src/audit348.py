"""Export the original objective, every row identity, and its symbolic support."""
from collections import Counter
import numpy as np
from study import A,Q,R,H,rows,out,md,sh,jd,panel
def main():
    V=[];Rr=[];S=[]
    for r,t,c in panel():
        lo,hi=np.array(t["opts"]["bounds"]).T
        label=r["case_id"]
        for j,(l,h,x) in enumerate(zip(lo,hi,t["x0"],strict=True)):
            V.append(dict(case_id=label,variable=j,d=c.d,kind="metric_diagonal" if j<c.k else "cocycle",
                source_group=("".join(str(i) for i,g in enumerate(c.group) if g==j) if j<c.k else (j-c.k)//3),
                coord_axis=None if j<c.k else (j-c.k)%3,units="A^2" if j<c.k else "dimensionless",lo=l,hi=h,x0=x,
                lattice_type=c.a[19],end=t["output"]["x"][j],n=c.n,periodic_rank=r["rank"],
                periodic_edges=r["m"],parallel_edges=r["parallel"]))
        defs=[]
        for k,(i,j) in enumerate(zip(c.i,c.j,strict=True)):
            defs.append(dict(type="gram_residual",source_slot=k,i=i,j=j,weight=c.weights[k],target=c.targ[k],rho="r^2"))
        for k,i in enumerate(c.i[c.diag]):
            defs.append(dict(type="covered_repulsion",source_slot=k,i=i,j=i,weight=4*c.kc,target=c.bsig[k],rho="sigma^12 / max(q, 1e-10)^6"))
        for k,(i,j) in enumerate(c.pairs):
            defs.append(dict(type="uncovered_pair",source_slot=k,i=i,j=j,weight=4*c.ku,target=c.sig[k],cutoff=c.cut[k],rho="indicator(r_clamped < cutoff) * sigma^12 / r_clamped^12"))
        s=c.support()
        assert len(defs)==len(s)
        for i,(row,v) in enumerate(zip(defs,s,strict=True)):
            Rr.append(dict(case_id=label,residual=i,**row))
            S.append(dict(case_id=label,residual=i,kind=row["type"],n_variables=len(v),support_count=v.sum(),
                          dependency_bits="".join("1" if b else "0" for b in v)))
    out(A/"P348_Optimization_Variables.csv",V)
    out(A/"P348_Residual_Definition.csv",Rr)
    out(A/"P348_Variable_Dependency_Matrix.csv",S)
    accounting=rows(Q/"P344_numerical_gradient_profiling/P344_Gradient_Cost_Analysis.csv")
    assert sum(int(r["fd_extra"] or "0") for r in accounting)==49853
    out(A/"P348_Objective_Call_Accounting.csv",accounting)
    repo=R.parent.parent/"repositories/SLICES-v4.0.2/src/slices/core.py"
    md(A/"P348_Stage2_Objective_Mathematics.md",f"""
# Stage2 冻结目标的数学读出

入口为 P96 CpuGeometry 经 P95 包装调用 SLICES.to_structures，有限 27 像 GFN-FF helper 先构建静态有序角键 inner-product 目标 T。Stage2 的变量 x=(m,z)，m 有 k=1,2,3 个等长组对角度量 Å²，z 有 3(n−1) 个无量纲 cocycle 元素。图不能用自由原子 xyz 替代这组参数。度量 m_j 的上下界分别是冻结初始化对角约束乘 shrink²、(1.01 expand)²，z 由 δx 限定，本批在变量 manifest 明确。G_aa=m_g(a)，G_ab=G0_ab/√G0_aa/√G0_bb × √m_g(a)√m_g(b)。最终晶格由 Cholesky(G) 获得。

A=U·[C;Z]。U 是实际 inverse cycle-cocycle，C 是周期图周期回路整数积，Z 是余环连续参数；因此 raw 周期像先经图证书，迭代没有重新选邻居。树路径 P 的符号和顺序确定分数坐标 PA。非键排斥计算 q_{'{ij}'}=||((P_i−P_j)A)L0||₂，L0 是初始化 scaled lattice，保持固定。这部分没有每次最小镜像搜索。重新参数化和交换多重边会改变有序输入，不以同组成作等价。

令 y_k=(AGAᵀ)_{'{i_k,j_k}'}，r_k=y_k−T_ij。原生顺序遍历捕获的槽序列 k，重复索引保留。对角贡献为 r_k²+4Kc σ_i¹²·max(y_k,1e−10)⁻⁶，非对角贡献为  angle_weight·w_k·r_k²。有排斥时，按原 uncovered_pair 顺序继续加 4Ku·(σ_ij/s)¹²·1[s<cutoff]，s=max(q_ij,1e−8)。角键 Gram 拟合、covered clamp 与非键 cutoff 是不同残差类型。后者在截断处有有限跳变，两个 max 有折点。低位加法顺序和 BLAS 形状可能影响差分。因此数学等价和 FP64 逐位分开。

S 是由表达式非零系数、相关度量块、树路径及作用边得到的保守上界。默认 0 只在结构层可证不依赖处给出。未把当前尺度的零或小导数当成结构零；在合并多项式前避免用浮点近抵消转成结构零。坐标输出的包装、Cholesky 和 NequIP 属于解后流程。

SciPy 1.15.3 使用 fprime=None, approx_grad=True 的带界两点差分，abs_step=1e−8。m=10，factr=10⁷，pgtol=10⁻⁵，maxfun=maxiter=15000，maxls=20。历史 F=50,953，其中扰动 49,853、基点 1,100。原 R/C 计费包含在线搜索 FG 内做的扰动，不能重复归因。旧精确重复 49 次。历史 Euler 明确不复跑。

[真实源码]({repo}#L1545) · [调用]({repo}#L1879) · [原 P347]({Q}/P347_final_confirmation/P347_README.md)
""")
    md(A/"P348_GO_STOP_Decision.md","""
# P348 裁决

GO 到 Jacobian 结构认证。变量、残差、周期像和真实权重已封存。GFN 独立力没有进入 Stage2 导数。先确定冲突图能否得到严格的少列上界，再判断是否实现彩色扰动。
""")
    print("audit",len(V),"variables",len(Rr),"residuals",len(S),"certified support rows",flush=True)
if __name__=="__main__":main()
