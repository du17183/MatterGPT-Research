# P422_B06 · Dimensionless scaling

x=S z and g_z=Sᵀg_x. Revisit only where box scaling can preserve physical stopping.

历史 N19 已验证可逆二次幂缩放。一般对角 S 将原物理投影梯度容差变成逐坐标条件，SciPy 原生 pgtol 接口无法表达等价条件。未引入新的停止合同。

冻结接口为 Reparametrization changes original projected gradient。风险为 Native stopping in z can prematurely pass。历史对照 `P343_P347_gfnff_gradient_solver_discovery/P346_twenty_direction_pilots/N19;P343_P347_gfnff_gradient_solver_discovery/P346_twenty_direction_pilots/N20`。文献 `BLNZ` 解析见 P416 统一文献表。
