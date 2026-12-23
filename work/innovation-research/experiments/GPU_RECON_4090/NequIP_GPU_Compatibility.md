# G03 冻结 NequIP CPU/GPU 兼容性

官方 NequIP OAM 0.1a 记录的 S cutoff 为 4.5 Å、L 冻结模型元数据为 6 Å。两个 S 编译件存储的命名 tensor 逐个哈希 一致。官方 S 包来自已验证的上一轮资产。OAM-L 直接尝试相同冻结 TorchScript 文件的 CPU/GPU map_location，在表中只列实际成功的数值比较。编译环境使用 PyTorch 2.9.0+cu128、NequIP 0.17.1。[官方模型记录](https://zenodo.org/records/18775904)

|模型|同坐标 CPU/GPU 对数|最大能量差 eV/atom|最大绝对力差 eV/Å|最大绝对应力差 eV/Å³|
|---|---:|---:|---:|---:|
|L|18|1.57e-06|5.92e-06|2.47e-07|
|S|18|7.8e-07|1.32e-05|3.28e-07|

实际图核查 12 对，边多重集合一致 12/12，原始边顺序一致 12/12。 S 的完整优化结论见 G02。L 比较用于冻结 P0 单点用途。已保存的模型把 TF32 缺省关闭，额外试验仅改变 matmul 设置。

[权重与 cutoff 回执](environment/nequip_tensors.json) · [逐份数值对照](CPU_GPU_Numerical_Comparison.csv) · [完整精修](N13_Refinement_Stability_Report.md)
