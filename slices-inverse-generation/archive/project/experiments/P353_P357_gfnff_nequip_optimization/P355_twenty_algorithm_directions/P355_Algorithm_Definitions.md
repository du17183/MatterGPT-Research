# 实测候选机制

## Q01 按可行区间直接枚举中心超胞边

I_e=∏([-1,1]∩([-1,1]-t_e))，按原槽序合并。O(E+K log K)。旧方案边界见 P337 D09稳定CSR，后者仍物化27E掩码。本项使用冻结 P96 来源和 实现D09 stable CSR。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)

## Q02 不可变参数文件的内存驻留

保持文件内容与参数模式，比较同字节文件的 memfd 路径，初始化仍执行。O(B)一次复制。旧方案边界见 P337 D10绕过NBF文本，D14复用真实输出。本项使用冻结 P96 来源和 同原参数路径 native。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)

## Q03 拓扑分量独立原生初始化

按NBF无向分量分别初始化和回映所有行；必要条件是参数不跨分量耦合。O(N+K+∑T(Nc))。旧方案边界见 P337 D13裁掉旁观节点；此处导出全分量且检验耦合。本项使用冻结 P96 来源和 单次完整 native 从NBF。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)

## Q04 原生拓扑输出调用者缓冲区复用

仅在全量覆盖证据下复用四个已分配缓冲区，逐字节核对；O(B+A) native copy。旧方案边界见 P337 D15裁剪行，P339缓存函数值；此处每次写全量。本项使用冻结 P96 来源和 同ABI重新分配数组。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)

## Q05 虚拟原子重编号后参数可交换性

检验T(P·X)=P·T(X)及重映后的参数多重集。O(N+K+T(N))。旧方案边界见 P337 D14要求输入字节完全相同；不缓存结果。本项使用冻结 P96 来源和 原生有序NBF与精确目标。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)

## Q06 原生线性代数线程的依赖验证

对同一个ABI输入选择不同共享库线程数，逐位检查并报告读到的并行后端。O(T(N))。旧方案边界见 P312和P313流水线调度；此处只测试一次native调用。本项使用冻结 P96 来源和 Threadpool one及原生ABI。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。native + 完整 P96 12 对 + 等两核资源实际执行。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)

## Q07 单槽相邻变更对非邻接参数的敏感性

删一个互反NBF邻接槽，检查不接触该边的导出键变化，否证局部更新前提。O(T(N))。旧方案边界见 P339依赖DAG，P349优化目标支撑；此处是vendor拟合。本项使用冻结 P96 来源和 GFN同一NBF全量初始化。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)

## Q08 中心角键的倒排资格证书

为每一有效中心共端点建立许可无序三元组；拒绝无两条中心键的原生导出行后精确复用原汇编。O(A+K²)。旧方案边界见 P337 D11匹配保持槽，D15 native裁剪；本项在调用后只测试资格证书，证书不改 native。本项使用冻结 P96 来源和 同P337 D11全量hash join。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[GFN](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Vendor](https://github.com/pprcht/gfnff/tree/d88b1393e6464c3d3164cf85968ff9261a7e00c0)

## Q09 倒易方向界的精确周期邻接枚举

|Δf_k+t_k|≤r‖A⁻¹[:,k]‖ 后精确复核，以真实 cutoff 判定。O(N²R)。旧方案边界见 P337 D17跨步skin；此处构建新邻居且无缓存。本项使用冻结 P96 来源和 原始matscipy及同一checkpoint图。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html) · [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html) · [FP](https://doi.org/10.1137/0914050)

## Q10 原子周期重包裹时邻接电压传输

若r'_i=r_i+s_iA，取t'=t+s_i-s_j，测试集合及模型。O(E)。旧方案边界见 P337 D17位移skin；本项只针对整数规约。本项使用冻结 P96 来源和 改坐标后从头建图。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。实际 NequIP 调用和 928 帧对机会筛查。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html) · [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html) · [FP](https://doi.org/10.1137/0914050)

## Q11 同一晶体内无边分量的力可分解性

按真实邻居图分量重建子结构合并F、E、stress。O(E+∑model(Ec))。旧方案边界见 P337 D19跨晶体拼批；此处拆同一晶体及应力。本项使用冻结 P96 来源和 additive compare with one model call。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。90 个真实图的入口筛查，候选计算触发数 0。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html) · [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html) · [FP](https://doi.org/10.1137/0914050)

## Q12 固定接收端组内的边顺序低位敏感性

只反转接收端相同的边，检查同图的能量力应力。O(E)。旧方案边界见 P327固定模型缓存，P337 D19批归约；本项只改段内序。本项使用冻结 P96 来源和 matscipy原顺序同权重。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html) · [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html) · [FP](https://doi.org/10.1137/0914050)

## Q13 周期消息传播的实测可截断范围

计算单节点扰动前后的模型响应与h跳外的变化，明确能量梯度依赖。O(E+2model)。旧方案边界见 P308增量CIF，P339DAG；此处模型感受野的认证前置。本项使用冻结 P96 来源和 相同势两次全图预测。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实正向两次 + 模型层数与邻接包络界。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html) · [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html) · [FP](https://doi.org/10.1137/0914050)

## Q14 短图CPU线程交叉成本

对同真图测1/2线程切换，验证同输出且计配置开销。O(model)。旧方案边界见 P279 CPU/GPU dispatch；此处无跨设备路由。本项使用冻结 P96 来源和 单线程同权重及原布局。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Neighbor](https://docs.ase-lib.org/ase/neighborlist.html) · [Verlet](https://docs.lammps.org/stable/Developer_par_neigh.html) · [FP](https://doi.org/10.1137/0914050)

## Q15 负谱修补的BFGS方向

以H直接求解并对负本征空间修正符号，比较真实H方向。O(d³)。旧方案边界见 P337 D18只覆盖正定H；本项含负谱，不调优化器。本项使用冻结 P96 来源和 ASE完整eigh和历史D18。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [Updates](https://doi.org/10.1137/1031049) · [Eigen](https://geodesic.mathdoc.fr/item/NUMA_1978__31_132565/)

## Q16 受保护的BFGS双秩一逆更新

仅当当前H数值正定且两次分母可控，以Sherman–Morrison连续更新；比对完整BFGS方向。O(d²)。旧方案边界见 P337 D18每步Cholesky，D20平移消元；本项比较跨迭代逆更新。本项使用冻结 P96 来源和 原生ASE方向与D18 Cholesky强参照。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [Updates](https://doi.org/10.1137/1031049) · [Eigen](https://geodesic.mathdoc.fr/item/NUMA_1978__31_132565/)

## Q17 实测联合位移的初始力能量预测边界

用原始S势F、σ外推真实相邻状态能量，检验临界数值筛选的方向一致。O(N)加成对诊断。旧方案边界见 P290多层约束不使用精修状态，P337 D16同状态缓存。本项使用冻结 P96 来源和 两点原生OAM-S联合预测。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Parallel](https://aiichironakano.github.io/cs653/Plimpton-MD-JCP95.pdf)

## Q18 投影中心GFN电压图作为NequIP邻域必要边证书

把同请求的真实 quotient (i,j,t) 与第一精修状态matscipy图比，限制可证的重用。O(E)。旧方案边界见 P337 D12商图初始化；此处跨两个物理后端同构输入。本项使用冻结 P96 来源和 原生NequIP cutoff完整图。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Parallel](https://aiichironakano.github.io/cs653/Plimpton-MD-JCP95.pdf)

## Q19 原生初始化成本预估驱动任务排序

用可观察的NBF atom数和边统计作成本代理，测固定分配下的保守吞吐上界。O(N log N)。旧方案边界见 P312 Backpressure、P17 work stealing、P313流水线；不安排系统重跑。本项使用冻结 P96 来源和 同CPU请求真实耗时trace重放。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。使用真实请求计时重放；调度器实体未运行。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Parallel](https://aiichironakano.github.io/cs653/Plimpton-MD-JCP95.pdf)

## Q20 原生细化零步的投影力证书

U=Ase ExpCellFilter.get_forces，‖U‖row,max与原fmax比，核实调度是否本已零步。O(N)加真实力。旧方案边界见 P337 D16同态缓存；这里检查XYZ与cell联合收敛。本项使用冻结 P96 来源和 原生 ASE Optimizer.converged。正确性优先检验每个输出，包括可能未进入候选路径的状态。预期收益受该核实测占比限制。真实历史请求输入状态的局部 CPU Pilot。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Parallel](https://aiichironakano.github.io/cs653/Plimpton-MD-JCP95.pdf)
