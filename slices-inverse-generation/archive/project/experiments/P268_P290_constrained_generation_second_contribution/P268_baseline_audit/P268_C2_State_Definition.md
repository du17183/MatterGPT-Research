# 状态与约束


固定顺序为 header、atoms、second、image、edge（不同历史实现对 pending 首端点用不同变量名）。记录元素段长度 n、已触达节点 covered、待完成 u/v、边身份集合、已看到项和剩余 415 窗口预算。合法支持按未覆盖节点闭合下界和当前相位计算。返回两个端点和一个图像位构成周期边事件。EOS 许可单独检查状态是否在可闭合边界及覆盖，原生 SLICES 校验还检查完整图。ASCII token 解释、语义局限与实际实现通过冻结代码锁，不假设 C2 推导几何可实现性。

| 来源 | 相位 | 位置数 | ≤16 候选 | EOS 可选 |
| --- | --- | --- | --- | --- |
| dev | header | 96 | 0 | 0 |
| dev | atoms | 632 | 0 | 0 |
| dev | second | 5153 | 4791 | 0 |
| dev | image | 5153 | 0 | 0 |
| dev | edge | 5151 | 4759 | 3648 |
| val | header | 96 | 0 | 0 |
| val | atoms | 677 | 0 | 0 |
| val | second | 3820 | 3586 | 0 |
| val | image | 3820 | 0 | 0 |
| val | edge | 3819 | 3535 | 2362 |
| disc | header | 96 | 0 | 0 |
| disc | atoms | 697 | 0 | 0 |
| disc | second | 4059 | 3842 | 0 |
| disc | image | 4059 | 0 | 0 |
| disc | edge | 4057 | 3776 | 2418 |
