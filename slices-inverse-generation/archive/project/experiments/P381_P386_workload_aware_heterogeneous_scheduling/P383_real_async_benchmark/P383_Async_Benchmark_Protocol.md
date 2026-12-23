# P383 预注册执行

[冻结执行合同](../manifests/prereg.md) · [源码身份](../manifests/execution_source_lock.json) · [真实 Worker 资源](../manifests/cpu_map.json)

同一批任务同时入外队列，真实阶段结束决定下一次派工。暖态将池启动排除，冷态为每臂新建后端和 Worker。共同依赖导入单列，沿用宿主 OS 页缓存。[冷启动和各负载结果](../P386_Dev_Benchmark_Context.md)。
