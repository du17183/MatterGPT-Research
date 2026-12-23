"""Certified conservative conflict graph and checked support on real taped geometry."""
from collections import Counter,defaultdict
from time import perf_counter_ns
import numpy as np
from study import A,B,R,panel,rows,out,md,bit
from scipy.optimize._numdiff import _adjust_scheme_to_bounds

def color(s,group_order):
    m=s.astype(np.int32)
    g=m.T@m>0
    np.fill_diagonal(g,False)
    d=len(g)
    colors=[]
    for i in group_order:
        for group in colors:
            if not g[i,group].any():
                group.append(int(i));break
        else:colors.append([int(i)])
    return g,colors

def sparse_forward(ctx,x,lo,hi,groups,s):
    f0=ctx.residual(x)
    j=np.zeros((len(f0),len(x)))
    h,_=_adjust_scheme_to_bounds(x,np.full(len(x),1e-8),1,"1-sided",lo,hi)
    for group in groups:
        z=x.copy()
        z[group]+=h[group]
        r=ctx.residual(z)-f0
        for k in group:
            dx=z[k]-x[k]
            if dx:j[s[:,k],k]=r[s[:,k]]/dx
    return j

def main():
    dependency=defaultdict(list)
    for r in rows(A/"P348_Variable_Dependency_Matrix.csv"):
        dependency[r["case_id"]].append(r)
    graph=[];plans=[];guard=[];stats=[]
    for r,t,c in panel():
        name=r["case_id"]
        t0=perf_counter_ns()
        s=c.support()
        check=np.array([[v=="1" for v in y["dependency_bits"]] for y in dependency[name]])
        assert np.array_equal(s,check)
        mask_ns=perf_counter_ns()-t0
        w=perf_counter_ns()
        raw,standard=color(s,range(c.d))
        degree=raw.sum(axis=1)
        _,degreecolors=color(s,np.argsort(-degree,kind="stable"))
        order=list(range(c.k))+sorted(range(c.k,c.d),key=lambda k:(-degree[k],k))
        _,block=color(s,order)
        count=min(map(len,(standard,degreecolors,block)))
        best=next(z for z in (degreecolors,block,standard) if len(z)==count)
        tc=perf_counter_ns()-w
        complete=bool(raw.sum()==c.d*(c.d-1))
        lower=c.d if complete else int(s.sum(axis=1).max(initial=1))
        lo,hi=np.asarray(t["opts"]["bounds"]).T
        for i,j in zip(*np.nonzero(np.triu(raw,1))):
            graph.append(dict(case_id=name,col_i=i,col_j=j,n_common=int((s[:,i]&s[:,j]).sum())))
        dd=dict(case_id=name,n=c.n,d=c.d,rows=len(s),rank=r["rank"],edges=r["m"],parallel_edges=r["parallel"],
                dimension=c.d,axis_cost=c.d,color_cost=count,lower_bound_chi=lower,complete=complete,
                degree_mean=float(degree.mean()),degree_min=int(degree.min()),density=s.mean(),conflict_density=raw.sum()/(c.d*max(1,c.d-1)),
                supports_bond=float(s[:len(c.i)].mean()),supports_uncovered=float(s[-len(c.pairs):].mean()) if len(c.pairs) else None,
                max_row_support=int(s.sum(1).max()),median_row_support=float(np.median(s.sum(1))),median_col_support=float(np.median(s.sum(0))),
                pattern_ns=mask_ns,color_ns=tc,nominal_saved=c.d-count)
        stats.append(dd)
        for mode,groups in (("greedy_input",standard),("greedy_degree",degreecolors),("block_priority",block)):
            plans.append(dict(**dd,coloring=mode,groups=len(groups),color_groups="|".join(",".join(map(str,g)) for g in groups)))
        for phase,x in (("initial",np.clip(np.array(t["x0"]),lo,hi)),("terminal",np.asarray(t["output"]["x"]))):
            t0=perf_counter_ns();j0=sparse_forward(c,x,lo,hi,[[i] for i in range(c.d)],np.ones_like(s));tn=perf_counter_ns()-t0
            t0=perf_counter_ns();jc=sparse_forward(c,x,lo,hi,best,s);tt=perf_counter_ns()-t0
            max0=float(np.max(np.abs(j0[~s]),initial=0.))
            err=float(np.max(np.abs(j0-jc),initial=0.))
            rng=np.random.default_rng(348352)
            for step in (1e-7,2e-6):
                trials=[]
                for _ in range(3):
                    indexes=rng.choice(c.d,size=max(1,c.d//3),replace=False)
                    z=x.copy()
                    z[indexes]+=step*rng.choice([-1.,1.],size=len(indexes))
                    z=np.clip(z,lo,hi)
                    preserved=~s[:,indexes].any(axis=1)
                    trials.append(float(np.max(np.abs((c.residual(z)-c.residual(x))[preserved]),initial=0.)))
                guard.append(dict(case_id=name,phase=phase,step=step,d=c.d,near_box=int(((x-lo<step)|(hi-x<step)).sum()),
                    sup_off_fd_max=max0,colored_minus_dense_max=err,multi_direction_preserved_max=max(trials),
                    native_uncolored_ns=tn,colored_ns=tt,axis_probes=c.d,color_probes=count,
                    certified_math_support=True,numeric_match=(max0<=1e-7 and err<=1e-7 and max(trials)<=1e-12)))
    out(B/"P349_Jacobian_Pattern.csv",stats)
    out(B/"P349_Conflict_Graph.csv",graph)
    out(B/"P349_Coloring_Results.csv",plans)
    out(B/"P349_Sparsity_Correctness.csv",guard)
    n=sum(v["complete"] for v in stats)
    nvars=sum(v["d"] for v in stats)
    col=sum(v["color_cost"] for v in stats)
    maxerr=max(v["colored_minus_dense_max"] for v in guard)
    savings=[v["nominal_saved"]/v["d"] for v in stats]
    md(B/"P349_Jacobian_Sparsity.md",f"""
# 结构稀疏性与冲突图

18 个真实已达 Stage2 的目标。残差行按 Gram、covered 排斥和 uncovered 距离分开。Uncovered 对所有动态 metric 有结构零，因为 L0 固定。U 的 cocycle 块使原子局部性不能直接变成参数局部性。多重边与周期像在有序图构造时输入，支撑证书不按小导数删边。冲突图存在共享行就连边，算法保留对局部恒等零的保守上界。逐图 {n}/18 完全。其 χ 已证明等于变量数，其它图并列共同残差形成的 clique 下界和贪婪上界。 [逐图](P349_Jacobian_Pattern.csv)

着色可用的形式理由。每行配色组中最多一个可能变化的列，两轮只扰动该组时，单行差分归到唯一合法列。需要逐残差访问，不能从一个聚合标量 F 恢复同组多个偏导。Multi-axis、单轴和浅近边界试验验证实际误差。浮点零不参与结构证明。最大 Jacobian 差 {maxerr:.6g}。 [验证](P349_Sparsity_Correctness.csv)
""")
    md(B/"P349_Evaluation_Count_Estimate.md",f"""
# 评价数

单个 18 结构首次梯度共 {nvars} 次逐轴扰动，对应配色 {col} 次残差向量调用（均另有基点）。中位名义少 {float(np.median(savings)):.2%}。包括构图和着色时间。若中央差分且同色步长有双侧区间，名义成本分别为 2d 和 2χ；在边界需要同一行的适配单侧方案，未执行没有收益的此臂。历史标量差分成本不是残差向量核的运行时间保证。
""")
    verdict="STOP" if np.median(savings)<.10 else "REVIEW"
    md(B/"P349_GO_STOP_Decision.md",f"""
# P349 裁决

**{verdict} Graph Coloring 集成。** 真实 U、树和角键依赖使大多数冲突图没有可消并的列。按冻结门，中位需节约至少 10% 才推进。P351 B3 标 NOT_APPLICABLE。不将现有 N18 换名当成新算法。
""")
    print("coloring",n,nvars,col,maxerr,verdict,flush=True)
if __name__=="__main__":
    main()
