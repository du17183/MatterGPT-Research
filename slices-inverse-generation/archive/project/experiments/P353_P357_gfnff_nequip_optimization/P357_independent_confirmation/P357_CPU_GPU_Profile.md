# CPU 计时合同

compute-1 单线程。实际设备和模型均为 CPU，torch 构建带 CUDA，CPU Profiler 尝试设备枚举后记录 gpuGetDeviceCount 100。无 CUDA 张量与 kernel，GPU 性能未测。perf、py-spy 不在 PATH，保留 cProfile、native 边界观测、Torch CPU op 与 RSS。主机 NUMA 与线程环境保存。 [入口](../src/runtime.sh) · [环境](../logs/host_metadata.txt) · [工具日志](../logs/probe354.log)

8 个重建 worker 的启动中位 91.422 s，含 import、反序列化及模型自检。单独 get_calculator 反序列化加自检 1.344 s。冷启动不分摊到每条阶段记录。单帧 torch profile 包含探针 clone，不把算子百分比外推到所有请求。 [RSS](../P353_gfnff_target_build_profiling/P353_Memory_Profile.csv) · [算子和分配](../P354_nequip_refinement_profiling/torch_cpu_checkpoint_profile.txt)
