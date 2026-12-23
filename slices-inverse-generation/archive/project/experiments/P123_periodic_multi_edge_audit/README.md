# P123 Periodic Multi-Edge Representation Audit

截至 2026-12-02，P123 A–G 审计完整，最终 **CONDITIONAL GO**。训练、GPU 和完整重建调用均为 0。500 请求、495 认证标签、105 持出，以及 25,225 个绑定真实标签已按源重核。

- [最终裁决](P123_GO_STOP_Decision.md)
- [源码](P123_Source_Code_Audit.md) · [数据流水线](P123_Data_Pipeline_Audit.md) · [B0–B4](P123_Representation_Comparison.md)
- [真实数量](P123_Multi_Edge_Analysis.md) · [Strata CSV](P123_Multi_Edge_Statistics.csv) · [全量原始和规范边](data/all_raw_and_canonical_edges.jsonl.gz)
- [反例](P123_Toy_Graph_Tests.md) · [信息丢失](P123_Information_Loss_Report.md) · [误差与 Oracle](P123_Geometry_Error_Association.md)
- [查新](P123_Literature_Audit.md) · [待授权协议](P123_Optional_I02B_Protocol.md) · [SHA](SHA256SUMS)

## 复现

使用项目既有 environment/.venv/bin/python。CUDA_VISIBLE_DEVICES 为空，PYTHONDONTWRITEBYTECODE=1，数值和 Torch 线程设为 1。设置 PYTHONPATH 指向 repositories/SLICES-v4.0.2/src 和旧固定 runtime/deps，MPLCONFIGDIR 指向新运行目录。依次运行 src/edges123.py、src/replay123.py、src/geometry123.py、src/pyg123.py、src/gfn123.py、src/archive123.py、src/report123.py、src/verify123.py。原生和几何计算不会调用外部 GFN-FF 势。源码中读取冻结 GFN 目标，原值不重算。实际 P120/P122 源路径 SHA 在 data/census.json。

首轮几何分析从 JSON 载入时把 tuple/list 混比较，495 条诊断未准入。原失败输出和日志在 [attempts](attempts/geometry_001)。在输入边转换为统一整数三元组后，使用原冻结划分和门槛复跑，495/495 成功。
