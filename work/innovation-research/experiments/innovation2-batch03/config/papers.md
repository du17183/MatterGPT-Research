# Batch03 文献与实现

P6，Chuin Wei Tan、Marc L. Descoteaux、Mit Kotak、Gabriel de Miranda Nascimento、Seán R. Kavanagh、Laura Zichi、Menghang Wang、Aadit Saluja、Yizhong R. Hu、Tess Smidt、Anders Johansson、William C. Witt、Boris Kozinsky、Albert Musaelian，[High-performance training and inference for deep equivariant interatomic potentials](https://arxiv.org/abs/2504.16068)，2025 年预印本版本，[方法 §II](https://arxiv.org/html/2504.16068v1)，[NequIP 源码](https://github.com/mir-group/nequip)。方法覆盖计算图转化、训练及推理编译、张量运算优化。采用预印本身份，不推断会议。

I11 的本地假设来自检查冻结 P0 与 TorchScript 实际调用链。E3 使用的 P0 只读取总能量，完整接口还包含位置和应变的反向求导。保留同一模型字节、邻接、化学势校正和单位，把 P0 的单结构调用限定在能量子图，其他输入回到原调用。B3 仍需要力，保持原样。没有把论文的编译器贡献或通用自动微分裁剪主张为原创。

另一因子只复用 [Batch02-I11](../innovation2-batch02/I11/README.md)。与原有 D4 启动优化分开比较。其余方案为自拟任务组合，未主张基础算法本身首次出现。
