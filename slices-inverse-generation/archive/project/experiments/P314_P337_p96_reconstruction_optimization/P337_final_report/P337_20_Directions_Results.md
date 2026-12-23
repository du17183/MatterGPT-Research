# 20 项结果

{'CONDITIONAL_GO': 6, 'IMPLEMENTATION_BLOCKED': 1, 'INCONCLUSIVE': 1, 'STOP': 12}。完整结论以每项质量合同为准。

- [“保序根路径共享”](../P317_direction_01/GO_STOP_Decision.md) · CONDITIONAL_GO。开发集 62/62 坐标逐位一致。36 个留出请求全臂完成，26 个成功 CIF 身份一致，状态、几何诊断和已记录原生求解器目标调用数均 36/36 一致。累计耗时 248.21→198.29s，减少 20.11%（95% CI 13.81% 至 26.97%）。P6 稠密子程序速度区间重叠，8 条 CIF 身份不同，1 条状态改变。仅放行到工程候选。
- [“稀疏目标保序累加”](../P318_direction_02/GO_STOP_Decision.md) · STOP。62 个完整目标 stencil 中 61/62 位级一致。最大有限差分绝对差 7.11e-07；累加即使同序仍有幂实现差异。端点替换停止。
- [“差分弧列秩一更新”](../P319_direction_03/GO_STOP_Decision.md) · STOP。弧矩阵最大绝对误差仅 3.55e−15，但完整目标只 7/62 位级一致。含病态样本的有限差分最大绝对差 8.84e+100，主门失败。绝对极值受目标重尾放大，详见逐结构记录。
- [“有限差分盒活跃集证书”](../P320_direction_04/GO_STOP_Decision.md) · CONDITIONAL_GO。56 个真实 stencil 中活动集合逐一相同，验算前保留 2566/3267 对。全路径加速未确认；一阶近邻活跃区与 P6 已有解析求解重叠。
- [“差分槽批量张量化”](../P321_direction_05/GO_STOP_Decision.md) · INCONCLUSIVE。62 个真实 Gram 子式，批量矩阵乘与逐点算子在此面板相同。SciPy 反向通信和最终几何路径未替换，完整收益未核实。
- [“优化器重复试探精确记忆”](../P322_direction_06/GO_STOP_Decision.md) · STOP。8 个真实求解、3 种实现，均 5,155 次调用和 5,155 次实算，精确缓存零命中。各臂依次运行，表面计时改善不能归因于缓存。
- [“度量种类缓存”](../P323_direction_07/GO_STOP_Decision.md) · STOP。局部位级一致。固定度量预计算比参数缓存更小，继续构造字典无益。
- [“零影响变量消元”](../P324_direction_08/GO_STOP_Decision.md) · STOP。实际 735 个候选列中严格零列 0。未删除变量，优化收益为零。
- [“保序有界邻接表”](../P325_direction_09/GO_STOP_Decision.md) · CONDITIONAL_GO。63 个真实 NBF 文本及中心键槽逐字节一致。NBF 构造成本只占 P314 总时间约 1.95%，整个 P96 工程接入待证。
- [“无文本拓扑入参”](../P326_direction_10/GO_STOP_Decision.md) · STOP。63 组解析输入相同，另 3 组执行 frozen vendor 后完整字典相同。原生文本解析只占约 0.02%；直接接口可用，实际整体收益太小。
- [“带方向优先的目标槽连接”](../P327_direction_11/GO_STOP_Decision.md) · CONDITIONAL_GO。63 个目标测试中 Gram、索引与权重逐位一致。不同检索策略以同一份实际 vendor tape 对比；冻结 P96 目标装配的独占时间很小。
- [“商图原生周期拓扑初始化”](../P328_direction_12/GO_STOP_Decision.md) · STOP。6 个真实结构的原生 periodic 调用均运行；中心键只定位 2–44 条，已匹配键的目标绝对差最高 1.076。端点回放没有放行。
- [“有限拓扑分量去旁观节点”](../P329_direction_13/GO_STOP_Decision.md) · CONDITIONAL_GO。6/63 才有可裁剪分量。6 组全保留对照中中心目标 Gram、角槽及权重逐位一致，核算 native 总耗时减少 18.44%。未证明全局电荷或中心目标之外的原厂字段相同，完整端点合同未验证，不能直接替换。Fortran bond-sum 警告保留。
- [“原参数签名严格跨请求去重”](../P330_direction_14/GO_STOP_Decision.md) · CONDITIONAL_GO。历史 8100 请求中 exact raw 重复余量 1042。另在 128 个重复图预选组、331 真实请求中严格签名较 raw 仅新增 2 次命中，8 对 vendor 重复 hash 对比相同。此富集比例不能推广到全体或新生成。
- [“目标槽驱动 native 输出裁剪”](../P331_direction_15/GO_STOP_Decision.md) · IMPLEMENTATION_BLOCKED。实际完整导出含 75481 条键，其中 3657 条匹配中心键（仅键计数 4.84%，角保留率另待证）。局部 Python 输出包装量化，C 接口没有按目标槽过滤的选择器。
- [“同状态力应力请求合并”](../P332_direction_16/GO_STOP_Decision.md) · STOP。12 个真实阶段几何，冻结 ASE cache 内一个力势调用已同时得到力和应力。显式合并没有减少相对原生前向。
- [“可证周期邻域复用”](../P333_direction_17/GO_STOP_Decision.md) · STOP。12 个真实阶段输入叠加小扰动，边集合全对、顺序全变，最大力分量差 0.0098398 eV/Å。原生 matscipy 比 ASE 参考快得多，严格力输出门失败。
- [“正定 BFGS 免对角化”](../P334_direction_18/GO_STOP_Decision.md) · STOP。12 个实际结构中的 46 个 ASE BFGS 采样步，Cholesky 最大步长差约 3.0e−10，超过 1e−10 门，1 个步骤组出现重现偏差；没有 CIF 准入证据。
- [“同权批量图属性执行”](../P335_direction_19/GO_STOP_Decision.md) · STOP。6 双图批次, 四组局部重复计时。4/6 批的属性输出差超过 1e−5，最大拼接字段差约 0.00272，冻结模型换批导致的差异未通过。
- [“平移零空间约化”](../P336_direction_20/GO_STOP_Decision.md) · STOP。46 个真实 Hessian 样本有 1 个超出 1e−8 步长等价门，最大偏差 6.89e−8。坐标正交投影不能自动保持变胞拟牛顿路径。
