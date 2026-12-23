# G05 动态收敛批处理

每条晶体持有自己的 ASE BFGS Hessian、晶胞和力阈值。在固定掩码保留完成行来测量无效工作，压缩移除完成行，FIFO 补位等待请求，尺寸分桶方案按原子与邻居数排序并实施原子预算。动态方案的 CPU 晶胞保护回退重新从原始起点开始并计入墙钟。回退栏为事件数，同一晶体可先走 GPU→CPU，再走 CPU BFGS→FIRE。可执行批长在 guard 的影响下可能迅速降低。8 槽已提交给力模型的 lane-evaluation 合计 {'fixed_masked': 2352, 'compact': 1596, 'fifo_refill': 1588, 'bucket_refill': 1584}。

|策略|请求|墙钟 s|独立收敛|回退事件|CPU 双向匹配|
|---|---:|---:|---:|---:|---:|
|cpu_bfgs_1|32|10.406|32|3|32/32|
|cpu_bfgs_4|32|8.182|32|3|32/32|
|gpu_single_1|32|13.489|32|6|32/32|
|fixed_masked_8|32|6.232|32|6|32/32|
|compact_8|32|6.143|32|6|32/32|
|fifo_refill_8|32|5.915|32|6|32/32|
|bucket_refill_8|32|5.762|32|6|32/32|
|fixed_masked_16|32|5.555|31|6|30/32|
|bucket_refill_16|32|5.510|32|6|32/32|
|torchsim_cell_fire_auto_False|32|1.244|31|—|1/32|
|torchsim_cell_fire_auto_True|32|7.312|31|—|1/32|

TorchSim 的原生 FIRE 固定批和动态策略是成熟方法比较，优化器和收敛定义与 ASE BFGS 有差异。即使内部批量的速度和图隔离成立，只要冻结 ASE 力的同状态对照、GPU 完成率或独立端点护栏失败，就不能用回退之后的收敛数字替代 GPU 路径的质量。自由压缩、补位本身属于既有批处理方法。16 槽分桶相对同容量固定批墙钟少 0.82%，Torch 峰值分配少 31.2%。分桶末态双向匹配为 32/32。

[ASE 接口调试记录](stage3_batch_refinement/invalid_run_notice.md) · [逐晶体原始结果](stage3_batch_refinement/native-graph-parity/optimizer_lanes.csv) · [排队与同步计时](stage3_batch_refinement/native-graph-parity/scheduling_steps.csv) · [全局图与 ASE 接口复核](TorchSim_Reproduction_Report.md) · [原生 FIRE 末态](stage3_batch_refinement/native-fire-geometry/structure_match.csv)
