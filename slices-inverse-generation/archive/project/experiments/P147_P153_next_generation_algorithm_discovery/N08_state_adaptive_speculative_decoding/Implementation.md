# C2 状态感知推测解码实现

当前重放原样支持 DAG。用分开的同硬件已有生产计时和当前 CPU 时钟，评估串行和重叠瓶颈。保持精确性时使用 min(p,q) 接受量与正残差；验证实际指针和同步需部署隔离 profiler。

[新实验源码](../src/) · [实际模型与依赖锁](../manifests/frozen_dependencies.json)
