# Worker 数对照入口更正

首次入口静态校验引用 Path 时漏导入 pathlib.Path。退出发生在任何后端或 Worker 启动之前，重试使用另存的入口、独立工作目录与日志。四/六 Worker、执行顺序、输入、执行核与质量检查沿用同一补充合同。首次日志为 logs/worker_count_pressure.log。
