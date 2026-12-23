# 本次实际耗时上限

本次 60 条开发请求完整 P96 累计 340.337 s，Stage 2 46.35%，GFN 构建 34.72%，NequIP 阶段 14.37%。直接计时的联合模型 23.436 s，占整个 P96 **6.89%**。该比例低于按上一轮可测子过程相乘得到的估算。保持其他成本时，完全去掉联合模型的当前累计降时上限 6.89%；想达到全程 3% 至少需要消去当前模型计算 43.57%。模型只降 25% 的理想全程降时 1.72%。

90 帧分解，用同一权重单独 freeze energy graph，分解计时中联合输出 90/90 数值相等；单次新进程重复在 89/90 帧原始字节一致。d_fast_18 首态出现非零力和应力差异，重复顺序与数值状态须保留。 [差异原表](bitwise_differences.csv)正向中位 2.999 ms，反向 4.572 ms，原生联合 7.848 ms。两种中位耗时仅用于规模比较。原生 Torch Profiler 取前八个进入精修的快组首态，三层分组的真实 TP 算式与局部 VJP 另见 P360。高耗时算子有 mm、mul、copy_、index_select 等，另有纯 Native JIT forward 自耗时不能归给张量积。按算子累计 self 时间前列为 forward 13.00ms · aten::mm 7.48ms · aten::mul 6.82ms · aten::copy_ 5.27ms · aten::index_select 5.16ms · aten::clone 2.67ms · aten::reshape 1.89ms · aten::as_strided 1.69ms · aten::slice 1.66ms · aten::view 1.64ms · aten::bmm 1.58ms · aten::sum 1.54ms。 [分解](P358_Force_Autograd_Profile.csv) · [算子](operator_time_summary.csv) · [原始全程](P358_Stage_Timing.csv)

新进程逐字节复核的首态差异并非有符号零。该态五次交错复测，第一次力分量最大差 (1.44×10^{-6}) eV/Å、应力最大差 (3.95×10^{-8}) eV/Å³，继续重复四次恢复一致。保留先调用分支与数字证据，不推定具体编译算子。 [逐次比较](bitwise_differences.csv)
