# Q06 完整开发 Pilot

Q06 四个 native NBF 首检导出逐位一致，阶段中位降时超过 30%，因此进入一个完整工程 Pilot。用已锁定的 12 条请求，比较共同有序 FP64 强基线 B3 与 B3 加 vendor libgomp 2 线程。每请求两臂按既有固定随机顺序交错，同一 worker 进程。只在 core.run_gfnff_helper 调用期间设置线程数，并核对返回时恢复为 1，不更换库或变更 NequIP、L-BFGS-B、初值、输出、90 秒看门狗。保留 GFN CPU-time 与墙钟。最终主统计 12 条总墙钟，独立确认门沿用本轮锁定规则；常规 OpenMP 加线程归为工程优化，P357 不放行。等 CPU 资源补充比较在代表性 NBF 配对上执行两单线程 worker 对单个双线程 worker，报告吞吐和输出。
