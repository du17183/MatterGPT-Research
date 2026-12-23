# P140 偏好与信用分配

D409 的上下文反转率证明个体质量排序遗漏集合状态。显式 SetDPO 与普通质量、几何多样性、打乱上下文、隐式偏好对照等量训练，实际系统门为 False。D410 的 LOO 对同域 E3/ALIGNN oracle AP 为 0.6975，普通 P0 为 0.0323。离线 RFT 实际系统门为 False。冻结比较和 CI 见 [DPO](P139_Preference_Training_Results.md) 与 [RFT](P139_RL_Training_Results.md)。

若 `X_i∼πθ(.|c)` 条件独立，则对每个 i，给定 `X_−i` 的 `E[∇ log πθ(X_i|c) V(X_−i) | X_−i,c] = 0`。因此去掉该项保留 `∇ E[V(X)]` 的无偏性。需要合法动作支持和实际采样分布匹配。历史 RFT 用的是风险受控的监督 NLL，无法据此标记策略梯度结果。顺序集合条件时独立性不成立。
