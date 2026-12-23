# P123 Batch 与表示工程审计

原生 strategy 4 对 **509** 条回放核对了有序原始边、全五列去重、Net 多边保真。语料统计的其余输入使用等价的纯 CPU 解析并与历史 P10 的规范输出核对。I01 495 条全部按原源 SHA/身份重连，314/76/105 划分保持冻结。验证了 I01 实际 CPU 特征 Batch 的形状为 [495, 20, 20, 7]。495 个图均在预处理后仅有端点槽和 padding。C2、I01 训练和模型权重未写。

在 495 个认证图上，有效原始无向边 **19,878**，B1 只去标签仍同数量，B2 仅余 **13,317** 无向端点对，B3 汇总为 **26,474** 个有向非空槽，B4 明确生成 **39,756** 条独立有向记录。其余稠密注意力槽为模型节点对的输入结构，各臂并不会分配一条真实图边给每个槽。GNN 实际邻居有效槽（含计算自环）为 31,373。DGL 本环境未发现。I01 从未使用 PyG 或 DGL。实际 PyG 2.8.0.post1 批回读逐位相等。额外调用 coalesce 后变为 26,474 条，极小例的 +x 和 −x 被求和为零。

B4 使用 CPU int64 的 edge_index（2,E）、edge_attr（E,3）、reverse_index（E）与 graph ptr。复验 reverse[reverse[e]]=e，反向端点交换，标签取负，还原和节点边界逐图一致。图归约后的 sum/mean/max 只扩展网络感受野，最终表示可逆性需要特定编码保证。本轮没有训练或调用新模型权重验证 end-to-end 批特征。

[按 scope 和划分的各步数目](P123_Representation_Counts.csv) · [真实批](data/B4_edges_cpu.npz) · [PyG 测试](data/pyg_batch.json) · [原生重放](data/native_parser_replay.csv)。
