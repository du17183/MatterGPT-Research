## Batch05-I12　跨层缓存地址公共式提升 Cross-Layer KV Address Hoist

领域为推理。Yang 等（2021）[Equality Saturation for Tensor Graph Superoptimization](https://arxiv.org/pdf/2101.01332)

假设　每层重复计算读写位置。

实现　在不可变索引作用域内提取公共整数表达式，使掩码与所有层读写共享。

计算　2L+1 次 index+1 变成 1 次。

无训练参数。直接安装到 DeviceLoop，在合法掩码和采样口径不变下复现原序列。

两带 Token 及全层有效 KV 一致，再以同输出完整吞吐超过开发三对照至少 5% 为目标。

与已有方案的差别　参考等价重写思想，不构造等价图，与 B01 联合散写不同，K/V 写操作保留。

风险　小整数核可能被其他阶段掩盖。

实测　开发 STOP。完整吞吐相对同底座 +0.38%，低于 5%。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I12/test.py 或 python -B I12/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
