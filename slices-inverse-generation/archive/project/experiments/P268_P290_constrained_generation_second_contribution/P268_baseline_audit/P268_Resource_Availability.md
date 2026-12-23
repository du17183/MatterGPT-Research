# 资源可用性


2026-12-07 北京时间检查了 compute-1 与 compute-2，三个时点均无可独占 H20。09:55 时 compute-2 GPU0 占用 668 MiB 且有两个进程。10:08 最后复核占用 29,106 MiB，仍不可独占。保留设备 UUID 与查询结果。只读取设备状态，无 GPU 进程由本实验启动。CPU 实验与离线 sm_90 编译完成。实机 GPU 项 I07–I12 保留 BUDGET_LIMITED。
[compute-1 早次](../logs/compute-1_recheck.txt) · [compute-2 早次](../logs/compute-2_recheck.txt) · [compute-1 最后复核](../logs/compute-1_final_check.txt) · [compute-2 最后复核](../logs/compute-2_final_check.txt) · [编译日志](../logs/cuda_wire_compile.log)。
