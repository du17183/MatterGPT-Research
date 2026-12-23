# 普通 batch 与有序编译 batch

按 SciPy 表示位移与盒边界构造 n 个单轴试探。共享静态周期输入，按 lane 计算 A、G 与 Gram；树递推保留原 IEEE 加/减顺序，距离只抽出原消费槽。编译 C 每个 lane 内用 libm、原槽顺序和原始左结合归约。编译禁用 FMA contraction 与 fast math，保留准确的非线性分支与 native f0。SciPy 接口返回同一 x 的联合 (F,g)。此实现降低每批耗时，仍逐一评价各扰动状态，不凭较少接口调用宣称减少 F。

普通 NumPy 批在 26/36 梯度点保持位级。编译批 36/36，局部实测中位 2.269 ms，D01 逐轴为 9.109 ms。工作数组估计和 RSS 列已保存；无 host-device 复制。CPU 2 子进程分支的热调度和冷启动另单列。版本确认前零假设是不能把这些结果当作跨系统保证。

[代码](../src/derivatives.py) · [局部性能](P350_Vectorized_FD_Results.csv) · [多进程](P350_Multiprocess_FD.csv) · [真实 FG 轨迹](P350_Adaptive_Stage2_Convergence.csv)
