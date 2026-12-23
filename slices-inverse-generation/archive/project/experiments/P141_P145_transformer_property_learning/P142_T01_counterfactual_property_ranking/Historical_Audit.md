# 历史可比性核查

D408 的两个结构、同组成真实交叉对要求未满足。本轮逐一保留真实晶体，只交换查询条件，使用连续距离定 margin，同训练数据有普通条件对比和固定 margin 两个直接对照。此前 BSP 回归与条件读出不同于此排序。

| 历史阶段 | 任务 | 出处 | SHA256 |
| --- | --- | --- | --- |
| 17 | Cross-Attention/条件 Gate | P17_cross_attention/reports/P17_decision.md | ab246e4be1e3ea4a81a3d93f4bcda55123204904bde6a0a3ebd5b4d4788ca9a9 |
| 21 | 条件编码和课程 | P21_condition_curriculum/reports/P21_decision.md | eb629609b678f12c7765772280582a5beba33b0c469663d5668575c89a866d47 |
| 22 | RBF | P22_rbf_eos_curriculum/reports/P22_decision.md | 0e16ffcfbf147ca40eec30be33c7db0f8061ee0dd485b2d136564a8996f97e6b |
| 42 | 同组成残差 | P42_composition_residual_identifiability/reports/P42_decision.md | 946d565eb745b33d4ecdbd5cfd6c3b1b9a94402f90977580937c8e07544799b2 |
| 76 | 结构-属性双向 | P76R_bsp_evaluation_and_training/reports/P76R_admission_decision.md | 520dbf790a47760308203d88dd2f5e65ad643d9746e0962f4c06232762f819b4 |
| 82 | 属性响应/大数据 | P82_large_scale_conditional_control_replication/reports/P82_final_decision.md | 2bbbad97ebd8e2fdbb783417bfd8a4141616dd6f3e3aa1d1a764bb71da1395c5 |
| 109 | 前缀预测漂移 | P109_frozen_same_state_prediction/reports/P109_GO_STOP_Decision.md | 82c581e99f82034549a12a1d8e262853364618516e91bc2a9a7d0a5c47b9b473 |
| 135 | D408/D409/D410 | P135_P140_d4_algorithm_enhancement/P135_GO_STOP_Decision.md | 09913a52ed5db9e0cb8aa2dfef99c750fd5516e910866bb1a3b13117ecbbb760 |

逐条判定、扫描关键字和范围见 [统一索引](../P141_data_and_condition_response/Historical_Experiment_Index.csv)。
