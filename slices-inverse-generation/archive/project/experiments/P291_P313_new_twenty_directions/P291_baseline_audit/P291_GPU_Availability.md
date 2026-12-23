# GPU 资源

GPU 2 通过独占预检，之后在该卡运行已完成的 GPU 任务。 compute-1 初查与尾查 8 张均有进程。compute-2 GPU 2 两次预检 10 MiB、0%、无计算进程。完成 I07、主体核与冻结模型 profile、确认组及后续强对照。其它用户进程未触碰。每段 2 秒采一次设备进程，退出后再查，持卡时间以启动至退出的保守墙钟上界。I07 0.012923 GPU·h，本轮 0.024135 GPU·h。同序 Triton 对照在两次 SSH 握手失败之后完成。

[主机一最后检查](../logs/compute-1_final_snapshot.txt) · [I07 主机二预检](../logs/i07_gpu_preflight.txt) · [本轮预检](../logs/new_gpu_preflight.txt) · [确认 GPU 进程](../logs/confirm_gpu_exclusive_sample.txt) · [GPU 退出](../logs/confirm_gpu_postflight.txt)。
