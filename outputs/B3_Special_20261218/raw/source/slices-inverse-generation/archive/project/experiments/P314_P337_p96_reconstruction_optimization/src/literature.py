"""Literature mapping tied to measured directions."""
import csv
from audit_stage import R
D=R/"P316_twenty_new_directions"
S={
"SLICES":("SLICES","https://www.nature.com/articles/s41467-023-42870-7","原文分阶段重建；现用代码的 Stage3 是 OAM-S。"),
"SCAN":("Blelloch，Prefix Sums","https://www.cs.cmu.edu/afs/cs.cmu.edu/project/scandal/public/papers/CMU-CS-90-190.html","共享前缀和扫描已有；FP64 固定左折叠要求不能随意结合。"),
"SUM":("Higham，Floating Point Summation","https://doi.org/10.1137/0914050","求和顺序影响舍入；端到端有限差分敏感性另测。"),
"PYTHRAN":("Guelton 等，Pythran","https://doi.org/10.1088/1749-4680/8/1/014001","数值 Python 的编译下沉已有。当前实测为 C 与 NumPy。"),
"BFGS":("Byrd 等，Bound Constrained Optimization","https://doi.org/10.1137/0916069","Stage2 的 SciPy L-BFGS-B 与 Stage3 ASE BFGS 分开。"),
"NUMDIFF":("SciPy 数值微分源码","https://github.com/scipy/scipy/blob/main/scipy/optimize/_numdiff.py","正式 Stage2 的逐轴盒差分和停止条件固定。"),
"HIGHAM":("Higham，Accuracy and Stability","https://doi.org/10.1137/1.9780898718027","已有浮点误差、条件性和残差分析。"),
"VERLET":("GROMACS Verlet buffer","https://manual.gromacs.org/documentation/2024.5/manual-2024.5.pdf","skin 与失效界已有。D17 检验变胞奇异值界。"),
"ASE":("ASE optimization","https://wiki.fysik.dtu.dk/ase/ase/optimize.html","BFGS、ExpCellFilter、近邻及缓存为实际本地对照。"),
"BLAS":("Netlib LAPACK DGEMM","https://netlib.org/lapack/explore-html/dd/d09/group__gemm_ga1e899f8453bcbfde78e91a86a2dab984.html","稠密 BLAS 是路径矩阵和 Gram 强基线。"),
"CACHE":("Python LRU cache","https://docs.python.org/3/library/functools.html#functools.lru_cache","固定精确键的缓存是已有实现。"),
"LICM":("LLVM，Loop Invariant Code Motion","https://releases.llvm.org/19.1.0/docs/Passes.html#licm-loop-invariant-code-motion","循环不变量外移已有。"),
"COLPACK":("ColPack 稀疏微分","https://github.com/CSCsw/ColPack","已有稀疏模式和 Jacobian 压缩。"),
"GFN":("Spicher 与 Grimme，GFN-FF","https://doi.org/10.1002/anie.202004239","有限拓扑、PBC 和静电域可改变目标。"),
"CSR":("Davis，SuiteSparse:GraphBLAS","https://people.engr.tamu.edu/davis/publications_files/toms_graphblas.pdf","稀疏存储与邻接迭代是成熟算法。"),
"VENDOR":("GFN-FF 实现","https://github.com/pprcht/gfnff","使用本地封存 topology.py、_lib.py 和动态符号认定 ABI。"),
"HASHJOIN":("PostgreSQL Hash Join","https://github.com/postgres/postgres/blob/master/src/backend/executor/nodeHashjoin.c","已有 exact-key join。D11 的额外约束为正向优先、首条命中和角顺序。"),
"EEQ":("Grimme Lab Multicharge","https://github.com/grimme-lab/multicharge","全局电荷约束已有；本地剪裁影响要实测。"),
"DFS":("Tarjan，Depth-First Search","https://doi.org/10.1137/0201010","树、DFS 和连通分量有经典先例。"),
"ISOM":("Junttila 与 Kaski，Bliss","https://users.aalto.fi/~tjunttil/bliss/","拓扑同构仅可检索候选，不能证明有序 NBF 或势输出相等。"),
"NEQUIP":("Batzner 等，NequIP","https://arxiv.org/abs/2101.03164","本地 OAM-S 的逐图字段见冻结 ASE 入口；源码 https://github.com/mir-group/nequip 。"),
"PYG":("PyTorch Geometric batching","https://pytorch-geometric.readthedocs.io/en/latest/advanced/batching.html","block-diagonal 图批处理已有。能量、力和应力须正确解包。"),
}
N=["保序前缀递推是工程精确实现，树递推与 P6 路径投影已有。","FP 有序编译为已有方法。","秩一代数与 P6 解析梯度目标重叠。","活跃集证书须超过现有距离与 Verlet 对照。","批量 BLAS 为成熟方法。","精确重复试探缓存为成熟方法。","固定参数缓存属于循环不变项。","零模式微分早有先例。","稳定 CSR 为成熟数据结构。","跳过文本仅优化 ABI。","哈希连接已有，重点为方向及顺序合同。","vendor periodic API 本身公开。","连通分量剪裁已有，GFN 语义约束关键。","严格键缓存需超过 raw hash。","输出物化边界是 API 约束。","ASE 原生已缓存。","变胞证书是局部扩展，Verlet 已有。","正定 Cholesky 与谱回退已有。","逐图 batch 后端已有。","消除平移模式已有，变胞耦合须证实。"]
rows=list(csv.DictReader((D/"P316_20_Directions_Registry.csv").open()))
body=["# 20 项方向的文献和源码定位","核查日期为 2026-12-08。阅读公开原文、文档或入口与本地活跃源码，文献扫描范围限于最接近机制。"]
for row in rows:
    body.append(f"\n## {row['id']} {row['name']}\n")
    for ref in row["refs"].split("|"):
        key,url,note=S[ref]
        body.append(f"- {note} [{key}]({url})")
(D/"P316_Literature_Audit.md").write_text("\n".join(body)+"\n")
(D/"P316_Novelty_Comparison.md").write_text("# 创新性去重\n\nP6 已有路径投影和解析梯度，P7 已做质量保护回退，P8 已检验负曲率。P291–P313 的 J16–J20 针对正式解码系统。详见 P314 历史索引。\n\n"+"\n".join(f"- {r['id']} {n}" for r,n in zip(rows,N,strict=True))+"\n")
(D/"P316_Feasibility_Analysis.md").write_text("# 可行性\n\n先做实测重复最高的树和目标子式，再做 GFN-FF，最后 OAM-S 与优化器。Fortran 选择性输出需要认证接口。NumPy 子式重排必须验算有限差分。固定势多图批处理必须有逐图输出。CPU 先行，36 个独立请求保留给候选确认。\n")
(D/"P316_GO_STOP_Decision.md").write_text("# P316 注册门\n\nGO 到 CPU 筛查。20 个机制依据实测 Stage2、GFN-FF 与 OAM-S 注册，分别做正确性、速度和新颖性裁决。\n")
