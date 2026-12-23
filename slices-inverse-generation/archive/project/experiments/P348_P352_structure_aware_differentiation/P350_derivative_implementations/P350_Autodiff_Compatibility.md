# 自动微分兼容性

原生 SLICES.func 的 NumPy 与 C 拓扑初始化不能直接由 Torch backprop 穿过。将固定已知图、U、常量、盒和当前 branch mask 作为已固定输入，在数学等价的 P6 Torch forward 图上比较。B5 在联合接口单独调用原生 f 值，AD 只提供梯度。块内的矩阵乘、sqrt 与乘幂可微。离散邻居关系、周期像、初始 GFN、硬 cutoff 和有界投影不参与普通自动微分。极近截断须单独判断导数意义。实际 CPU AD 最大梯度误差 2.2789e-09，没有执行 GPU、JAX 或新增 C++ AD。
