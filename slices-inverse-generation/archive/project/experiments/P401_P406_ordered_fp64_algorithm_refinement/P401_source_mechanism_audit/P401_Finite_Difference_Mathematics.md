# P401 差分数学

设 q 为 net.order。变量数 d=k+3(q−1)，晶格类型 1 用一个独立对角项，21/22/23 用两个且分别共享 yz/xz/xy，3 用三个。其余按 cocycle 行优先展开，边界为 ±delta_x。晶格长度平方上下界按原代码的选定对角来源乘 lattice_shrink² 或 (1.01·lattice_expand)²。固定的是初始格角余弦，非对角项依次做两次除法和两次乘法恢复。无 cocycle 的原生分支直接保留初值，跳过优化。

G 为参数化的度量，T 为固定周期及可变 cocycle 的拼接，A=U·T，Q=(A·G)·Aᵀ。非对角槽项为 (angle_weight·weight_k)·(Qij−targetij)²。对角槽项为残差平方加 (4·kb)·(σ_i/sqrt(max(Qii,1e−10)))¹²。开启未覆盖对斥力时，按 D01 路径累加坐标，乘固定缩放晶格 L 计算笛卡尔间距 r，r≥cutoff 时跳过，否则加入 (4·ku)·(σ/max(r,1e−8))¹²。先累计 Gram 槽，再累计有效未覆盖对。目标为 GFN-FF 目标几何的拟合损失。

全坐标用 SciPy FP64 two-point 单边差分，初始 h=+1e−8。若 x_i+h 与 x_i 相同，则换为 sqrt(eps64)·sign₊(x_i)·max(1,|x_i|)，其中 sign₊(0)=+1。界调整可以翻转符号，或缩短至两侧中较远的边界。分母使用实际 FP64 加法后的 x_i′−x_i。每个分量计算 (f(x^i)−f(x))/(x_i′−x_i)。新包装显式拒绝零或非有限分母。正式数值验证限定在非退化、原生有界 P96 路径。

[参数化与界](../../P396_P400_final_second_contribution_validation/manifests/original_sources/core.py#L1387) · [目标](../../P396_P400_final_second_contribution_validation/manifests/original_sources/core.py#L1545) · [差分点](../../P396_P400_final_second_contribution_validation/manifests/original_sources/derivatives.py#L11)
