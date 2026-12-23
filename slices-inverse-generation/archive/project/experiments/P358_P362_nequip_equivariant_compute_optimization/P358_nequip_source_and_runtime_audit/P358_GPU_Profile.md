# 硬件可见性

主机 compute-1。本执行上下文没有 /dev/nvidia*，nvidia-smi 无法同驱动通信。没有证据可认证可达的空闲独占 GPU，SM、寄存器、shared memory、H2D/D2H、Nsight 和 CUDA 计时均 HARDWARE_BLOCKED。唯一可复现实测是 CPU 单线程。PyTorch CUDA 构建号保留，不据库名推断实际设备。CPU Profiler 生成 device-query error 100，只记录实际 CPU 活动。GPU 用量 0 GPU·h。 [探针](../logs/gpu_visibility.log) · [实测日志](../logs/profile_compute_archive.log)
