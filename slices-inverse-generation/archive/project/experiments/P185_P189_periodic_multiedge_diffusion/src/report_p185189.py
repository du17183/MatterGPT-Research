"""Write the historic audit and its preregistered diagnostic contrasts."""
import csv
import json
from collections import Counter,defaultdict
import numpy as np
from data189 import ROOT,OLD,D,P185,write_csv,dump

a=json.loads((P185/"audit.json").read_text())
check=json.loads((P185/"conditional_stats_solver_check.json").read_text())
test=list(csv.DictReader((P185/"P185_Denoising_Diagnostics.csv").open()))
x={k:defaultdict(list) for k in ("single","multiple","whole_positive_group","random_equal_positive")}
for r in test:
    x[r["scope"]][r["composition"]].append(r)
rolls=[]
for k,by in x.items():
    r=[q for part in by.values() for q in part]
    p=sum(int(t["masked"]) for t in r)
    n=sum(int(t["predicted"]) for t in r)
    tp=sum(int(t["recovered"]) for t in r)
    rolls.append(dict(scope=k,structures=len(r),compositions=len(by),masked_positive=p,precision=tp/n,recall=tp/p,
                 exact=sum(t["exact"]=="True" for t in r)/len(r),NLL_positive_per_edge=sum(float(t["nll_sum"]) for t in r)/p,
                 quantity_mae=sum(int(t["cardinality_error"]) for t in r)/len(r)))
write_csv(P185/"P185_Denoising_Summary.csv",rolls)
whole,shuffle=x["whole_positive_group"],x["random_equal_positive"]
assert whole.keys()==shuffle.keys()
d=[]
for comp in whole:
    s=[whole[comp],shuffle[comp]]
    right=[sum(float(x["nll_sum"]) for x in q)/sum(int(x["masked"]) for x in q) for q in s]
    d.append(right[0]-right[1])
d=np.array(d)
rng=np.random.default_rng(185189)
bounds=np.quantile(d[rng.integers(len(d),size=(20000,len(d)))].mean(1),[.025,.975])
dump(P185/"matched_mask_nll.json",dict(effect_nats=d.mean(),CI95=bounds.tolist(),pairs=len(d)))
( P185/"P185_B1_Architecture_Audit.md").write_text("""# P184 B1 实际实现

【已直接核查】冻结模型 B1 将排序后的周期边三元组展开为 u、v、tx、ty、tz 的 129 个完整事件槽，余量填 NULL。原子列表作为已知条件，节点位置和槽编号可见。正向在所有槽独立抽 U(0,1)，低于 t 时遮蔽整个事件，NULL 能被遮蔽。训练 t 均匀采在 [0.04,1)。旧生成的每槽反向揭示时刻独立且均匀。若同层揭示多个槽，在相同骨干输出条件下按槽分别抽样，每槽先选 NULL/存在、u、v，再依次选 tx、ty、tz。8 次提议只接受首个合法不重复的三元组，失败按真实请求登记。共享注意力、已有事件、编码排序和重复拒绝会产生最终依赖，因此 B1 的图级预测并不是同端点 27 条独立 Bernoulli 的模型。

真实历史源码 [model184.py](../../P180_P184_gauge_feasible_discrete_diffusion/src/model184.py) 与 [sample184.py](../../P180_P184_gauge_feasible_discrete_diffusion/src/sample184.py)。历史两臂各 344,517 参数、6,000×32 次正式曝光，B1 训练入口 100.92s，B2 90.13s，整个 P184 0.10693 GPU·h。历史位移条件和 P179 意义未改变。
""")
fail=list(csv.DictReader((P185/"P185_57_Failure_Cases.csv").open()))
n_nonconnect=sum(int(r["components"])>1 for r in fail if r["primary_code"]=="F11")
n_lowrank=sum(int(r["rank"])<3 for r in fail if r["primary_code"]=="F11")
(ROOT/"P189_B1_Failure_Analysis.md").write_text(f"""# B1 失败发生在哪里

【已直接核查】512 个同预算请求，455 提供合理 CIF，57 失败全量关联到生成和对应的 P96 收据。5 个事件提议耗尽（F02），42 个 C2 和原生均拒绝（F11），进入 P96 后 7 个数值失败（F12）、3 个几何筛查失败（F13）。这 42 个拒绝图均有无边覆盖的真实输入节点，重构失败之前已发生结构覆盖缺口。其中 {n_nonconnect} 个商图有多个分量，{n_lowrank} 个周期秩低于 3。低秩和断连与其他性质共同出现，不作单独故障计数。F01、F03–F10、F14 无额外互斥首要故障。图上的度、周期内边组数量和候选字段都按逐条记录提供。

【由数据推断】本批 B1 首要瓶颈是原生终态前的节点覆盖。这些图没有唯一真值周期边，不能将没有生成某种多重边解释为失败根因。P185 有预测任务对照，但没有完成干预后证明多重边的改变能挽救这些失败。

[57 个失败与收据](P185_multiedge_dependency_audit/P185_57_Failure_Cases.csv) · [全部 512 个 B1 请求](P185_multiedge_dependency_audit/P185_All_B1_Endpoints.csv)。
""")
base=check["cluster_nll_gain_CI"]
diag="\n".join(f"| {r['scope']} | {r['recall']:.2%} | {r['exact']:.2%} | {r['NLL_positive_per_edge']:.4f} |" for r in rolls)
(ROOT/"P189_MultiEdge_Dependency_Report.md").write_text(f"""# 周期多重边受控诊断

【已直接核查】训练候选端点对 {check['train_pairs']:,}，非空不同标签集合 {check['train_group_sets']} 种。验证中 {check['validation_set_coverage']['total']:,} 个非空组，只有 {check['validation_set_coverage']['unseen']} 个标签组合未见。与 P123 的已存在组比例不同，此处统计候选空间显式包含空组。元素对、度、秩、规模分层及标签共现见明细。

【由数据推断】同端点预测试验用 8,000 个训练结构和 2,368 个持出验证结构构造探测。预测 ±轴方向的响应标签，比较是否加入同端点 γ=(0,0,0) 指示。控制端点元素、组外度数、组成份额、节点数和响应标签种类。受控试验没有覆盖所有可能的组内交互关系。第一次迭代到 240 未完全收敛，保留原结果。相同目标与样本把优化器上限增至 1000，模型在 {check['solver_iterations']} 步收敛。{check['composition_clusters']:,} 个验证组成簇的平均 NLL 改善 {check['cluster_mean_nll_gain']:+.6f} nat，95% CI [{base[0]:+.6f}, {base[1]:+.6f}]。逐 probe 平均弱正向，组成等权主口径没有稳定增益。

【已直接核查】256 个组均有至少 3 个已知正边。共同正边数的配对中，整组遮蔽相对随机正边遮蔽的 NLL 差 {d.mean():+.4f} nat/边，95% CI [{bounds[0]:+.4f}, {bounds[1]:+.4f}]，独立组成数 {len(d)}。精确恢复率均 1.56%。这里遮蔽的是 B1 的正事件，空槽是否被选从源语义读取。完整 27 通道的组噪声由 P186 单独对照。诊断不说明此预测损失差传导到 CIF。

| 遮蔽 | 正边召回 | 精确集合恢复 | 观测正边 NLL |
|---|---:|---:|---:|
{diag}

[完整训练共现表](P185_multiedge_dependency_audit/P185_MultiEdge_Statistics.csv) · [单请求诊断](P185_multiedge_dependency_audit/P185_Denoising_Diagnostics.csv)。
""")
