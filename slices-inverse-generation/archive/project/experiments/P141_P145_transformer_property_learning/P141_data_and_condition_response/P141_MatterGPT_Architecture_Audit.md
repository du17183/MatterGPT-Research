# P141 · MatterGPT 源码与权重

P14 双条件是有身份的原生模型，8 层/流、两个独立因果流共 16 个 Block，hidden 512、8 个 head、183 token、415 序列位置，条件沿两个独立分支各增加一个位置。源码 `@PROJECT_ROOT@/repositories/SLICES-v4.0.2/MatterGPT/1_train_generate/model.py:178` 的 `MatterGPT.__init__` 与 `:267` 的 `forward`。仓库示例 ini 的 hidden 256 不是本轮运行配置。

| 原训练 Seed | 参数 | 属性输入维数 | Checkpoint SHA256 |
| --- | --- | --- | --- |
| 42 | 51371008 | 2 | 0e754948f630b655ecb002632c8cb2c7b702cbfe0e5c3782b5f5bbb2b92ff0b2 |
| 43 | 51371008 | 2 | e674bde478800ae2d7b3e759826c60aa148763f72ddf32f6d1cd2ffdd98aa29e |
| 44 | 51371008 | 2 | 006e8c3d9bd48c9f2415039aa44a4a5af54c3f71e215481b6aa65c1a54254ee7 |

属性顺序由 P14 config 固定为形成能（eV/atom）、PBE 带隙（eV）。默认读 CSV 原数值，无 zscore，也没有可用的缺失位掩码；本地 `scripts/baseline.py` 读取属性列，`dataset.py:58` 组成张量。请求必须给两个有限数。形成能、带隙一同线性投影为属性首槽，晶系为另一分支 7 维浮点 one-hot。组成由强制 SLICES 的原子头部声明和首端点编码，数值条件 stem 中没有单独的组成向量。

两分支融合为 concat→线性→LayerNorm→183 类无偏 linear，切掉首个条件位置后预测下一个 Token。历史 MLE 为 `F.cross_entropy`；本轮对齐真实 Token 与 EOS，padding 用 −100，CPU 上手算同损失逐位通过。训练-only K2 对融合的 h_t 作残差 Block 和共享词表输出。历史 PRA 在 P92 源码 `models92.py` 注入引用读出，不能直接替换 C2 mask。

P116 当前系统沿用 9301–9303 单形成能主干和外部带隙参考。对照源在 [双与单条件锁](../manifests/baseline_checkpoints.json)。CPU 用真实 checkpoint 比较了 Native dense 与本轮 2 维条件打包的 B2 的首生成位置，最大 logits 差 2.86e-06。C2 位掩码与生成边界文件保持原 SHA，当步分布经 C2→温度→top-k/top-p→独立 tape。
