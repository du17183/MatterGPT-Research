# P116 历史条件与外部目标

P111–P115 的历史目标与生成记录逐项索引。归档 141 个冻结或可定位结构化输入，P111–P115 提取 1,581 行条件证据。保守排除的组成来自全部 MP-20 三划分、原 v4 三划分、D20000 以及可定位生成与目标汇总。模型实际 D20000 监督元素集 86 种。未解析历史自由生成请求中的潜在组成时，证据范围以所列来源为界。P115 的 104 条原条件均为历史用过的固定目标。本轮所用目标及正式顺序预先封存。

外部 Alexandria 3D PBE；已用 8 份官方响应，1024 个去重 ID。P26 用过的 64 条 ID 一律排除。历史组成上比较 FP32 形成能 ±1e-4 eV/atom、引用 CIF 身份和双方 StructureMatcher。训练及词表元素未覆盖列 C 并排除。A/B 的保守资格为 {'A': 111, 'B': 771}；Pilot {'A': 16, 'B': 16}、正式 {'A': 64, 'B': 64}。判为 B 的目标以已核查历史数据为准。参考标签来自外部源，不是本轮生成结构的 DFT。API 数据版本保留 immutable_id、last_modified、响应 SHA；未进行固定分片成员认证。

[逐来源覆盖](../manifests/historical_coverage.csv) · [历史条件行](../manifests/historical_target_conditions.csv) · [目标接纳与排除](../manifests/target_admission_ledger.csv) · [冻结目标](P116_Test_Set_Manifest.csv) · [Alexandria 数据](https://alexandria.icams.rub.de/datasets.html)。

## 分数据集的组成归属补充

目标 manifest 中历史评价组成标志采用最保守的历史暴露并集，包含原监督集、MP-20 三份排除集与已读历史 ledger，并非每个 A 都出现在实际评估或 D20000。实际 D20000 归属与 A/B 交叉计数 {'pilot': {('A', True): 4, ('A', False): 12, ('B', False): 16}, 'test': {('A', False): 32, ('B', False): 64, ('A', True): 32}}。MP-20 train/val/test、v4 train/val/test、真实 P81 D20000 及已记录 P111–P115 对照覆盖分别列出，每个来源都有 SHA。阈值曾影响的精确目标只在可核查的校准/验证记录上登记，单个历史目标对 checkpoint 选择的决定性作用始终限制在实际记录。

[逐目标来源归属](../manifests/target_source_membership.csv) · [来源 SHA](../manifests/membership_sources.csv)。

## 历史结构身份覆盖

审计记录按原文件路径与身份关联，非推断恢复。1581 条结构化记录按阶段为 {'P111': 781, 'P112': 224, 'P113': 168, 'P115': 408}，字段缺失数为 {'composition': 264, 'formation_energy_target': 264, 'reference_bandgap': 264, 'material_id': 840, 'cif_sha256': 904, 'prompt_sha256': 264}。历史同组成新条件的量化核查只使用有记录的条件与已解析的可比 CIF。没有身份的旧结构不视作已经确证等价，也不把缺字段算成新记录。训练和历史集合的组成交集通过数据集原表扩充，见逐目标来源归属。
