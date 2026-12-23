# GPU-RECON-4090 复现入口

工作区仓库为 `work/innovation-research`，分支 `research/gpu-reconstruction-4090`。该分支始于冻结基线 `new-server-rebuild-20261210-v2`。流程从当前机器原恢复仓库使用已认证的三件 MatterGPT 冻结权重、NequIP、ALIGNN、SLICES-v4.0.2 和两份 Python 环境。实际主运行使用 seed-9301。Py3.12 的 TorchSim 环境在 `work/innovation-torchsim-venv`。

- [主结论](Final_Second_Innovation_Decision.md) 和 [科研状态](G01_G10_Research_Total_Table.csv) 区分实测、部分完成与未执行。
- [实时交付](Real_End_to_End_Throughput.csv) 与 [全流程时间轴](CPU_GPU_Timeline.csv) 为程序生成，无历史回放输入。
- [图表](reports/figures) 支持查看规模、轨迹敏感性和时间预算。
- [校验清单](SHA256SUMS) 从本目录执行 `sha256sum -c SHA256SUMS`。

`source/run_pipeline_pair.sh LABEL ROSTER COUNTS` 在目录不存在时创建新运行。已运行如 `staged`、`best-barrier`、`overlap`、`bounded`。标签前缀选择相应策略。保持输入顺序、预注册预算、GPU 进程、CPU 资源和所有 D4 回执。G01 另启用 `P96_ARM=capture` 保存真实 Stage 2 输入。若需要完全相同的拆分，见 [冻结数据回执](datasets/split_receipt.json)。

`source/benchmark_stage2.py` 从 G01 捕获的真实入口构建测试，`source/geometry_endpoint_check.py` 和 `source/endpoint_proxies.py` 对通过数值护栏的终点执行冻结几何后半程和代理。TorchSim 使用 `source/ase_bridge.py prepare` 在原环境导出 ASE 起点，再在 Py3.12 运行 `source/benchmark_nequip_batch.py`，最后回到原环境进行结构匹配。所有脚本均可用 `--help` 查阅选项。
