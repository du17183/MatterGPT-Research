# 资源

GPU·h **0**。两台 H20 主机有现有进程，未占用设备。P247 前缀审计和旧 I16 重演均走 CPU，均 4 PyTorch 线程。首轮因果索引错误留存，复跑通过。原 GPU 预算 4+4+4 GPU·h 没有动用。

| 命令日志 | 墙钟 | user s | system s | 峰值 RSS KiB | 退出 |
| --- | --- | --- | --- | --- | --- |
| distributions.resources.txt | 0:11.06 | 8.68 | 0.99 | 1265256 | 0 |
| i16_replay.resources.txt | 0:18.37 | 29.14 | 1.61 | 1664608 | 0 |
| prefix_audit.resources.txt | 0:18.13 | 20.12 | 1.36 | 1551248 | 1 |
| prefix_audit_aligned.resources.txt | 0:18.89 | 21.05 | 2.00 | 1668544 | 0 |

旧 I16 两臂重演共 272,724 个训练 Token、256 更新。PFGP 0 训练 Token、0 新模型前向生成、0 新 CIF，未来头 FLOP、KV Cache、D4 和 GPU 端到端成本均未执行。P247 真实静态前缀前向见统计，不能算成 PFGP 独立生成。CIF 及属性均复用冻结 P246 端点。
