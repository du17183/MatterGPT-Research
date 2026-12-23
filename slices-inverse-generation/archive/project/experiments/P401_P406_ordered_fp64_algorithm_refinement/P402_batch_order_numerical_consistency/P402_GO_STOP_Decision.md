# P402 PASS

24 组成；有优化轨迹的 D01 请求 22 个。R0/R3 与 R4 的严格场景 506 组，目标 506 组逐位、梯度 506 组逐位。局部检查共 572 个配置，区别项序、行序、回填、分块、矩阵 C/F 布局与线程。首个最小数值差异及接受点变化另见 [逐事件对照](P402_First_Solver_Divergence.csv)。

正式对比 CPU 线程固定为 1。2、4 线程配置由 threadpoolctl 在单物理核亲和性 worker 中核验结果，不作为多核性能加速证据。首次 micro 配置入口错误单独保留，修正后只运行该臂并附 [修复记录](../manifests/p402_instrumentation_correction.md)。未到达 Stage 2 的原始失败/退化状况进入完整 P96 分母，轨迹分母另列。
