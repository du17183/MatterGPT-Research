# B01 计算机制

以实际盒宽 w_i=u_i−l_i 定义 h_i=10⁻⁸·max(0.25,w_i)，随后用冻结边界调整。参照使用固定 h、max(1,|x_i|) 标准尺度和只扩晶格组的步长。除固定差分点外每分量仍只支付 1 个扰动目标。

证据入口 `P417_B01_adaptive_step`。参照：[P416 统一文献和来源](../P416_research_registry/P416_Literature_Audit.md)。
