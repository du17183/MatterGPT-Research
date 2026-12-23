## Batch05-I11　按需捕获与状态恢复 Transactional Bucket Capture

领域为推理。Liu 等（2026）[Foundry: Template-Based CUDA Graph Context Materialization for Fast LLM Serving Cold Start](https://arxiv.org/pdf/2604.06664)

假设　预捕获冷启动可能浪费未用长桶。

实现　首桶预捕获，首次跨桶保存设备状态及预热会触及的 KV 行，捕获后原址恢复。

计算　成本=首桶+Σ命中长桶(保存+捕获+恢复)。

无训练参数。直接安装到 DeviceLoop，在合法掩码和采样口径不变下复现原序列。

两带 Token 及全层有效 KV 一致，再以同输出完整吞吐超过开发三对照至少 5% 为目标。

与已有方案的差别　参考论文持久化模板；本地为按需捕获。与 B04-I11 进程依赖裁剪、B04-I12 掩码表无关。

风险　长尾序列会触发所有桶。

实测　开发 STOP。完整吞吐相对同底座 -0.61%，低于 5%。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I11/test.py 或 python -B I11/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
