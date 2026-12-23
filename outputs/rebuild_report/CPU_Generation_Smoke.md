# 三个冻结检查点 CPU 生成

**READY。** 3 份 MLE step 2000 权重每份 216,661,707 字节。GitHub Release SHA256 和仓库冻结模型清单全部匹配。

| 训练 seed | 严格加载 | 前向次数 | 终态 | 策略 4 原生解析 |
| --- | --- | ---: | --- | --- |
| 9301 | 通过 | 90 | EOS | 通过 |
| 9302 | 通过 | 90 | EOS | 通过 |
| 9303 | 通过 | 102 | EOS | 通过 |

每条使用归档的组成与形成能条件、183 个词表 ID、415 位置窗口及配对随机流。最初的官方入口因两个 P30 目录匹配同一通配符而选错路径。本机适配器指定冻结组件表里的 C2 模块，重跑原官方入口通过。Git 跟踪文件保持干净。

[初次错误](evidence/cpu-official-generation.log) · [官方复跑](evidence/cpu-official-generation-resolved.log) · [真实生成收据](evidence/cpu_generation.json)
