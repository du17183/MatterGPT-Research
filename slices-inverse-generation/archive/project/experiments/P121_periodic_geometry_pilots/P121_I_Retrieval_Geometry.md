# P121-I 跨组成周期图检索和几何迁移

**STOP。** CPU 墙钟 59.307 秒，GPU 0。

## 算法与对照

检索训练集，只看节点数、无元素标签的周期图候选桶及精确电压图见证。用见证的原子映射、整数基与 switching 变换把训练 donor 的坐标和晶格搬运至测试图，再赋测试符号。查看统一匹配与体积对数误差。随机同 N 和元素原子序数描述最近邻均只用训练。未找到证书时明确保留请求。这个阶段不运行额外 force-field 优化。

## 先定判据

至少 10% 测试图可搬运，同时几何比组成检索更接近；正式替换还需同预算原生对照。

## 数据与结果

训练库 1578，测试 498。可认证迁移 63.25%，严格端点匹配 110，逐请求 {'NO_EXACT_DONOR': 172, 'TRANSFERRED': 315, 'UNRESOLVED_DONOR': 11}。仅在可迁移交集比较体积绝对对数差 {'abs_log_volume': 0.2728325135743973, 'random_abs_log_volume': 0.36213716309524846, 'composition_abs_log_volume': 0.19798761534339163}。该交集结果无法外推无 donor 的条件，也无同预算重建对照。

[逐目标检索试验](data/I_transfer.csv) · [机器记录](data/I_decision.json) · [Pilot 合同](manifests/pilot_contract.md)。
