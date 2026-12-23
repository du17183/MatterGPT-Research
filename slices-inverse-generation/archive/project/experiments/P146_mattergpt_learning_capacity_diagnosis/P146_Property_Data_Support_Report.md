# 属性数据支持与可辨识性

【已直接核查】 可信 A 池认证双属性 24,324 条，训练 19,508、Validation 2,368、Calibration 2,448；本认证池内仅单属性及缺失标签均为 0。原标签为有文件身份的 CDVAE MP-20 历史 Materials Project 数值，结构/CIF 源已认证，通用每条 DFT task、泛函和修正细节未全部恢复。形成能单位 eV/atom、带隙 eV，模型训练接收原单位。T01 距离及生成容差属于单独的评估尺度。历史 B 是 C2 事件语料，C 是代理偏好，未混入广池 MLE。组成分组且没有打开 Final。

| 分割 | 组成 | 多结构组成 | 形成能差≥.175 | 带隙差≥.25 | 同一配对同时满足 | 组内方差形成能 % | 带隙 % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Train | 17678 | 1238 | 0 | 378 | 0 | 0.0031 | 0.6446 |
| Validation | 2161 | 147 | 0 | 40 | 0 | 0.0032 | 0.6460 |
| Calibration | 2220 | 173 | 0 | 45 | 0 | 0.0038 | 0.4985 |

| 留出分割 | 模型 | 指标 | MAE | R² | 同组成中心化 MAE |
| --- | --- | --- | --- | --- | --- |
| Validation | P0_comp | eform | 0.2945 | 0.8400 | 0.0111 |
| Validation | P0_comp | gap | 0.6637 | 0.4785 | 0.1279 |
| Calibration | P0_comp | eform | 0.3031 | 0.8300 | 0.0115 |
| Calibration | P0_comp | gap | 0.6643 | 0.4636 | 0.1135 |
| Validation | P1_comp_graph | eform | 0.2835 | 0.8561 | 0.0453 |
| Validation | P1_comp_graph | gap | 0.6701 | 0.4805 | 0.1551 |
| Calibration | P1_comp_graph | eform | 0.2943 | 0.8422 | 0.0536 |
| Calibration | P1_comp_graph | gap | 0.6650 | 0.4679 | 0.1487 |
| Validation | P2_graph | eform | 0.5728 | 0.4210 | 0.1318 |
| Validation | P2_graph | gap | 0.7722 | 0.2556 | 0.1968 |
| Calibration | P2_graph | eform | 0.5582 | 0.4466 | 0.1377 |
| Calibration | P2_graph | gap | 0.7664 | 0.2606 | 0.2148 |

【由数据推断】 有利于识别组成间趋势的数据量大，固定组成形成能的真实目标对远少于总样本数。性状与组成有关的线性诊断仍不足以判定能否实现逆生成。[逐组成支持](P146C_mle_learning_curves/composition_label_support.csv)、[联合标签覆盖](P146C_mle_learning_curves/joint_label_bins.csv)与[预测代理回归](P146C_mle_learning_curves/property_heldout_ridge_scores.csv)可复核。诊断模型的晶系为已知输入，其他结构特征仅用序列图摘要，主要揭示信息尺度。
