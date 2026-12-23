# N19 增量验证与 CIF 重建流水线

## 适用问题与历史边界

测量同资源下周期约束增量维护是否命中 P96 端到端瓶颈，并限定可安全共享的计算。

P10 已测试按精确输入复用。P96 具有按完整有序 SLICES 和重建种子的受守卫入口。P107–P109 已优化推理调度。这里新增的是整数环约束增量查询与冷重建实测归因。 [reconstruction_backend.py](../P96_component_aware_backend_repair/src/reconstruction_backend.py)、[P159S_End_to_End_Timing.csv](../P159_supplementary_validation/P159S_End_to_End_Timing.csv)

## 数学模型

对边 u→v 维护带向量偏移的并查集。合并根时保持 t+p(u)−p(v) 的势差，形成环时该差是风绕向量。在线维护循环张成的精确秩及连通分量。删除重建，因为删边可能换基或断连。

## 算法与正确性

DAG 按 Token 解析→带标签图→端点/平移/组成→原生验证与参数化证书→几何重建→CIF/几何规则→E3→属性。无相互依赖的请求走冻结 worker 池；同请求属性在 CIF 校验后可以并行。缓存关键为输入、配置、权重、种子和实际阶段身份，图认证可在增量组件复用，普通 exact cache 保留。

每个非树边产生一条基本环，加入独立风绕向量即得到相同秩。图同构不约束初值、局部优化数值路径或几何参数族，不能根据 E2 复用其 CIF。几何层发生局部边变化时重算。原生失败和超时依然走原有收据。

## 协议

160 个真实图的单进程整数查询比较全重算、增量和强基线 final-only。再用历史 15 个冷批 P96 逐任务计时定位可能节省范围。

## CPU 与历史结果

160 个真实图，1,702 次查询，分量与秩 1,702/1,702 一致，并与 NetworkX 分量和 P10 独立秩实现交叉验证首尾状态。在请求有相同查询需求时，全重算 0.3549 s，增量 0.0803 s，约 4.42 倍。只需终点时，强基线端点重算 0.0472 s。测试 1 线程，删除保持按图重算。

P159-S 的 15 批历史冷重建（共 960 输入）中，953 个记录含 worker 时间，950 个收据带两个符号阶段计时。已测 worker 合计 3107.88 s，符号构造/求解仅 1.9045 s（0.0613%）。冷批端到端计时合计 1451.78 s。在这些可计时检验项中不计额外干销地删除全部 1.90 s，整线墙钟也只对应 0.131% 的上限量级。已经命中的 exact work reuse 为 0。无权把响应延迟差推广到服务利用率与最终吞吐。机器可见 180 个逻辑 CPU，标称 1.9 TiB 内存。历史共享 JuiceFS 只确认挂载类型，I/O 吞吐与队列分布未单测。增量与 P96 全量重建的等核拓扑加速生产试验为 NOT_RUN。

[N19_Incremental_Certificate_Microbenchmark.csv](P164_N19_N20_algorithmic_systems/N19_Incremental_Certificate_Microbenchmark.csv)、[N19_Frozen_P96_Service_Receipt_Times.csv](P164_N19_N20_algorithmic_systems/N19_Frozen_P96_Service_Receipt_Times.csv)

## 裁决

STOP。频繁查询下有 CPU 微基准收益，整个 P96 通道的已计时可消除部分太小，无法带来预设的整线收益。尚无由增量改变几何合法率的证据。
