# 实际资源

历史 I07 单独持卡预算 0.5 GPU·h，实际保守上界 **0.012923 GPU·h**。新方向上限 12，本轮保守上界 **0.024135 GPU·h**。两者合计 **0.037058 GPU·h**。采用启动至退出计时，包含 CPU import 及 CUDA 建立之前耗时。GPU 任务预算分别登记，脚本墙钟上限每段 1400 s。真实用量不超过报告。独占监控每 2 s 采样，GPU 峰值实际以 torch allocator 和设备查询各自定义。

已记录工具阶段墙钟求和 477.40 秒，包含并行与失败，不能作为本轮绝对历时。CPU 源码、离线编译、历史标签与 CUDA 任务不重复摊销。重建对照使用已存 CIF/服务。没有新训练或新端到端生成。

| GPU 任务 | 墙钟保守 s | GPU·h 上界 | 退出码 |
| --- | --- | --- | --- |
| confirm_gpu_ledger | 32.3326 | 0.0089813 | 0 |
| edge_gpu_ledger | 6.6475 | 0.0018465 | 0 |
| i07_gpu_ledger | 46.5228 | 0.0129230 | 0 |
| new_gpu_ledger | 26.9442 | 0.0074845 | 0 |
| triton_gpu_ledger | 20.9606 | 0.0058224 | 0 |

| CPU/运行阶段 | 分段墙钟 s | 退出码 | 证据 |
| --- | --- | --- | --- |
| confirm_gpu | 32.24 | 0 | [confirm_gpu.resources.txt](../logs/confirm_gpu.resources.txt) |
| edge_gpu | 6.55 | 0 | [edge_gpu.resources.txt](../logs/edge_gpu.resources.txt) |
| fast_sample_compile | 0.42 | 0 | [fast_sample_compile.resources.txt](../logs/fast_sample_compile.resources.txt) |
| fixtures | 8.99 | 0 | [fixtures.resources.txt](../logs/fixtures.resources.txt) |
| fixtures_collision | 118.16 | 1 | [fixtures_collision.resources.txt](../logs/fixtures_collision.resources.txt) |
| fixtures_first | 143.1 | 1 | [fixtures_first.resources.txt](../logs/fixtures_first.resources.txt) |
| fixtures_sequential_hook | 12.04 | 1 | [fixtures_sequential_hook.resources.txt](../logs/fixtures_sequential_hook.resources.txt) |
| geometry_cpu | 12.08 | 0 | [geometry_cpu.resources.txt](../logs/geometry_cpu.resources.txt) |
| heldout_export | 9.51 | 0 | [heldout_export.resources.txt](../logs/heldout_export.resources.txt) |
| i07_gpu | 46.41 | 0 | [i07_gpu.resources.txt](../logs/i07_gpu.resources.txt) |
| model_cpu | 10.81 | 0 | [model_cpu.resources.txt](../logs/model_cpu.resources.txt) |
| new_cuda_build | 0.62 | 0 | [new_cuda_build.resources.txt](../logs/new_cuda_build.resources.txt) |
| new_cuda_build_first | 0.31 | 1 | [new_cuda_build_first.resources.txt](../logs/new_cuda_build_first.resources.txt) |
| new_gpu | 26.85 | 0 | [new_gpu.resources.txt](../logs/new_gpu.resources.txt) |
| restore_cpu | 11.19 | 0 | [restore_cpu.resources.txt](../logs/restore_cpu.resources.txt) |
| runtime_cpu | 10.82 | 0 | [runtime_cpu.resources.txt](../logs/runtime_cpu.resources.txt) |
| simd_compile | 2.0 | 0 | [simd_compile.resources.txt](../logs/simd_compile.resources.txt) |
| simd_independent | 3.3 | 0 | [simd_independent.resources.txt](../logs/simd_independent.resources.txt) |
| simd_run | 1.16 | 0 | [simd_run.resources.txt](../logs/simd_run.resources.txt) |
| triton_gpu | 20.84 | 0 | [triton_gpu.resources.txt](../logs/triton_gpu.resources.txt) |

### 失败留痕

- CPU fixture 首次访问错误模块名 blocks，随后重试遇到前次遗留输出，再次修正挂钩到每个分支的 Block 元素。初次及后续日志和该阶段写出的只读快照分别保留，最终 1,282 读出完整。
- CUDA 首次离线编译缺数学常量头，保留日志。补头文件后在本地编出 sm_90。
- 同序 Triton 对照在两次 SSH 握手失败之后完成。 保留两次 SSH kex 关闭的原记录。
- 历史文件、P195 checkpoint、C2、P96、ALIGNN 与 D4 无修改。P146 Final 160 未接触。

[CPU 初次挂钩](../logs/fixtures_first.log) · [导出碰撞](../logs/fixtures_collision.log) · [容器挂钩](../logs/fixtures_sequential_hook.log) · [CUDA 首次编译](../logs/new_cuda_build_first.log) · [SSH 初次](../logs/triton_ssh_first.log) · [SSH 第二次](../logs/triton_ssh_second.log)。
