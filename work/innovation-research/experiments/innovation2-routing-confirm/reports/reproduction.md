# 独立三方复验与按需补采样复现

主复验六组使用 48 个此前未进入已归档组及可核验训练、验证、测试分割的新约化组成。另封存 48 个互不重叠的组成作为补采样验证组。六种运行顺序均匀分配给六个区组，三份权重各出现两次。每组成三次 B3 入口、六个固定 B3 工作进程，冻结 C2、并行原生校验、同一 RTX 4090 及同一 D4。开始计时后加载模型和 CUDA 图，原生校验、未选中的提议和流程收尾均包含在总用时内。

主组固定共享快版使用三条 IID 提议。原方案用同前缀分层六条提议。关闭分层版用 IID 六条提议。两种六选三均通过同一个周期绕行秩及严格周期图键选择三个 B3 入口。

按需补采样先在与固定共享快版相同的三条 IID 随机带上执行。少于三个原生有效、连通、绕行秩为 3 的不同严格周期图时，才用同一随机种子的第 4–6 条随机带运行第二个三槽 GPU 批次，合并后六选三。复用第一批的 CUDA 图。下一组成的第一批可以与上一组成的 CPU 原生校验重叠，输出仍按原组成顺序发布。第二批生成、等待校验和排序全部计时。

从恢复工作区根目录运行。复验需要能访问 RTX 4090 的环境。先跑主组，关闭分层版在任一区组未超过 10% 时使用第二组。

```bash
exp="$PWD/work/innovation-research/experiments/innovation2-routing-confirm"
(cd "$exp" && sha256sum -c config/SEALED_SHA256SUMS)
python3 -B "$exp/src/run_plan.py" confirm.json confirm
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
python -B "$exp/src/verify.py" confirm
(cd "$exp" && sha256sum -c config/ONDEMAND_SHA256SUMS)
python3 -B "$exp/src/run_plan.py" ondemand.json ondemand
python -B "$exp/src/verify.py" ondemand
```

运行器跳过已完成并有调度记录的臂。中断的臂需先保留日志再处理。审计校验所用硬件、模型权重、随机带、原生解析、三槽路由、冻结 C2 合法轨迹和实际 D4 终态。吞吐分子沿用 E3 去重后的合理 CIF 数，D4 交付数量单独计数。

[组成封存](../config/external-seal.json) · [主组执行顺序](../config/confirm.json) · [补采样组执行顺序](../config/ondemand.json)
