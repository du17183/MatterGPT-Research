# CPU 实测

3 份真实周期 CIF，各 3 个随机方向、3 个中心差分步长。27 条方向记录最大绝对残差 3.065e-09 Eh/Bohr。重复初始能量和梯度逐组核对。首次尝试将只适用于 from_nbf 的 parametrisation 传给坐标构造器，3 个异常及原日志保留；修订后的独立坐标原生接口按其 stock 参数执行，未触及冻结 legacy86_overlay 的拓扑调用，也没有替换 P96 目标。 [逐方向](P343_Vendor_Singlepoint_Final.csv) · [失败目录](vendor/)
