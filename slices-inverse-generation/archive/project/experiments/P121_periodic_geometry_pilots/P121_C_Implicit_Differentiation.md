# P121-C 固定原生分支的隐式梯度

**STOP。** CPU 墙钟 1.4016 秒，GPU 0。

## 算法与对照

复用 P6 Stage 2 原生残差、力几何近似和边界。归一化变量 \(z\) 中求 \(z^*(\theta)=\arg\min f(z)+\rho\|z-c-\theta v\|^2/2\)。若分支不变、内点、近驻定且 Hessian 正定，\(\partial z^*/\partial\theta=(\nabla^2 f+\rho I)^{-1}\rho v\)。解析梯度中心差得 Hessian，直接重解 \(\theta=\pm0.002\) 给独立中心差对照。检查最优解、重解端点和 Hessian 探针的分支标记。GFN-FF 目标产生、邻居表、投影活动集、Stage 3 不在可微合同内。

## 先定判据

有限差分相对误差≤1e−4；违反驻定、分支或曲率条件单列；局部梯度适用仅放行新设计。

## 数据与结果

选择 5 组原生几何上下文。逐案判定为 {'PASS': 5}。已通过检查的最大相对差 7.3801e-07。该结果只支持显式固定分支上的局部可微机制，Stage 3 和全局分支不在本结论内。

[有限差分及失败](data/C_gradient.csv) · [机器记录](data/C_decision.json) · [Pilot 合同](manifests/pilot_contract.md)。

P6 的真实序列化上下文 48 条，另恢复 P7/P8 同目标档案。共 184 条，182 条绑定，2 条没有求解上下文。组成划分 122/27/33。在事先限制的低维、独立集合中仅 5 个符合 C 计算入口，未达到 10 个可审计梯度的门槛。较大模型、收敛端点/近碰撞及 VJP 的可扩展性未验证。[输入覆盖](data/CH_scope.csv) · [扩展合同](manifests/ch_archive_extension.md)。
