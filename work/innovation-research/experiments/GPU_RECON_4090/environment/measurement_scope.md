# 资源计量口径

- G01 与 G09 的 GPU 任务易分离。CUDA event 的求和表示前向区间，可能包含排队或 CPU 提交间隔。NVML 250 ms 轮询为整张卡，含桌面和样本点之间未捕获的峰值。Torch allocation 仅记录 PyTorch 分配峰值。
- GPU 进程墙钟包括 Python 与模型加载、C2 及等待。pipeline 表若无 `generation.time`，以计时范围已知的核心时间单列。G09 的 CPU 核秒来自 GNU time 的 user + system，包含子进程并发，不能按墙钟相加。
- 精修单元实验使用实际运行秒数、模型调用数与峰值；Stage 2 同时报告 CUDA event 与 CPU 打包传输。CUDA event 指标适合比较同实验的模式。完整工作阶段与逐内核活动口径不同。
- 预算上限为 27 GPU·小时。报告不以生成进程秒数冒充整轮 GPU 计费。历史任务的秒数没有加到本轮实际吞吐。
