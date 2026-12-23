# Q09-A 原始训练数据恢复审计

**D1847 的原训练行和 D20000 的抽样带通过历史哈希认证。D20000 的完整训练行仍未认证。** 从原 CIF 可复现地编码全部 20,000 条，仍无法用重编码结果逐行判定外部 18,153 条是否与训练 Token 一致。现有证据允许构建一个新标记的 CIF 重编码语料，无法确认当前冻结 MatterGPT 的全量等价类训练频次。

## 源数据和冻结身份

按 P81 `P81_nested_splits.json` 读取 D20000 的有序 ID，以 `is_bound_label_source=True` 的唯一行绑定材料 ID、原源表行号、原 CIF SHA256、形成能和带隙。下载公开 CDVAE MP‑20 `train.csv` 后，对照 P81 原始版本锁，CSV 的 SHA256 为 `133bab58dba02d316f9f91174839f17802dce648be4e8659d1a42b32b97fa01d`，27,136 行。20,000 个入选样本逐行比对成功，包含 1,847 个历史锚点和 18,153 个 P26 外部代表。组成经原 CIF 解析获得。每个外部 ID 也复算 `P26B_` 身份中的源行摘要。D20000 所选序列的样本顺序直接来自 P81 清单，未用重编码结果重新排序或筛选。 [官方 MP-20 训练 CIF 表](https://github.com/txie-93/cdvae/blob/main/data/mp_20/train.csv) · [P81 数据版本和哈希](../../../../../slices-inverse-generation/archive/project/experiments/P81_supervised_data_scaling/manifests/official_MP20_identity.json) · [逐样本身份、属性和重编码收据](../raw/recovery.json)

本机归档、工作树、Git 历史及恢复包保留 P26/P81 的构建源码、历史源数据快照、P79 的 462 行训练子样本、嵌套训练 ID、属性别名和数据锁。本轮未找到 `D20000_rows.json`、外部 P26 全量原 SLICES 行表及对应原词元序列散列。历史 D20000 行级 Token 参照的状态为 **UNKNOWN**；三个现存权重和冻结词表保持原样。 [P81 数据锁](../../../../../slices-inverse-generation/archive/project/experiments/P81_supervised_data_scaling/manifests/data_freeze.sha256)

## 训练前处理与重编码边界

| 环节 | 源码与实际审计 |
| --- | --- |
| 序列化 | 外部 CIF 走源码锁定的 SLICES v4.0.2（`94ef8e079b69c37138159805e3c701b8df87a5d7`）、EconNN 和 strategy 4。历史锚点用当时保留的旧序列构造原训练行。 |
| 晶胞和编号 | 编码在原胞标准化确实减少原子数且约分化学式守恒时使用原胞。失败可回退原胞标准化之前的输入。边端点依据送入建图的站点索引，随该晶胞转换可能改变。 |
| 边序与多重边 | `get_slices4` 按建图返回的边序逐条写入，保留不同平移代表的同端点边。历史建库将 `dupli_check=False` 作为图首检配置，同时启用周期秩检查。训练构造未使用事后等价图排序来改写这些 Token。 |
| 规范化图键 | 审计在 Token 之外计算固定站点键，归一边顺序、反向、胞代表和平移轴变换，保留边多重性。它的等价范围有限，未验证任意站点重编号或一般整数晶胞基变换。 |
| BOS、EOS 与长度 | 已核对 183 个词元、BOS `>` 为 **40**、EOS `<` 为 **39**。历史目标最多 415 个，含 EOS；节点窗口 20。P81 对外部行执行原语法掩码回放。现用冻结 C2 复核 20,000 行、**2,876,001** 次目标动作，全部通过。 |

这里恢复了编码和词元处理，对外部样本未重新执行 B3 或三维评价。完全一致的历史运行环境与未保留的中间编码产物仍有证据缺口。 [P26 原编码入口](../../../../../slices-inverse-generation/archive/project/experiments/P26_dataset_reconstruction/src/structures26.py) · [P81 数据构建与角色标签](../../../../../slices-inverse-generation/archive/project/experiments/P81_supervised_data_scaling/src/data81.py) · [冻结编码实现](../../../../../slices-inverse-generation/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/src/slices/core.py)

## 三类恢复结果

| D20000 证据等级 | 样本数 | 占比 | 可核验内容 |
| --- | ---: | ---: | --- |
| 原训练行完整认证 | 1,847 | 9.235% | 复原全部 Token ID、BOS/EOS、顺序、属性与角色标记，D1847 整体行 SHA256 命中；P79 可见的 462 条原训练行逐条一致。 |
| CIF 重编码，历史行级匹配 UNKNOWN | 18,153 | 90.765% | 原 CIF、组成和属性绑定可核验，已有通过 C2 的重编码 Token 与规范图键。缺逐行原训练序列，无法量化真实相等或错序比例。 |
| 仅有身份属性，且无可用重编码 | 0 | 0% | 20,000 个原 CIF 均得到可回放序列。 |

另将这 1,847 个锚点的**官方源 CIF**单独重新编码，与已认证的原训练 Token 比较。1,817 条 Token ID 完全一致（**98.38%**），30 条仅部分恢复（**1.62%**），无法编码 **0**。30 条的 Token 序列不同，但 1,847 条的 Token 数、BOS/EOS 和固定站点规范化图键全部一致。这是同一来源 CIF 重编码可保留图而改变序列的实测例子，98.38% 不能外推到 18,153 条缺少参照的样本。

| 训练规模 | 有序样本 ID | Token 长度、节点数、形成能分位数 | 抽样带 SHA256 | 训练行 SHA256 |
| --- | --- | --- | --- | --- |
| 1,847 | 一致 | 一致 | 一致 | **一致** |
| 5,000 | 一致 | 一致 | 一致 | 不一致 |
| 10,000 | 一致 | 一致 | 一致 | 不一致 |
| 20,000 | 一致 | 一致 | 一致 | **不一致** |

D20000 抽样带能按固定种子和记录的五次换位复原到 `f46c4ea63f6f2d3aaec6eea35b668f085ee0f60851034f756e25718fde32c2c0`，第 435 步累计 Token 核对为 2,000,000。这认证样本访问索引及记录的长度差。候选行文件的 SHA256 为 `3c790c32aef37122e419db5560fd356552d99dafa6b62533ec3c56be64fb7548`，历史原行为 `2b3f4e34ce7f34bc6933977f315b5ae48426a34990452b41106cba2044888bc2`。整体不一致可能来自 Token、行字段或两者，外部实际差异逐行仍为 **UNKNOWN**。

**是否具备可靠等价类训练数据。** 精确恢复的 1,847 行在当前 Z0 口径全部为单例。20,000 行重编码候选中观察到 19,994 个单例及 3 个二元类，不能据此认证原训练分布中的等价类频次。在目前证据下，无法证明等价类均衡训练具有足够的监督支撑。 [认证的 D1847 原行](../data/D1847_certified_rows.json) · [认证的 D20000 抽样带](../data/D20000_certified_tape.npy) · [仅作审计的 D20000 重编码](../data/D20000_reencoding_candidate_rows.json) · [分位数、哈希与 C2 审计](../raw/token_audit.json)
