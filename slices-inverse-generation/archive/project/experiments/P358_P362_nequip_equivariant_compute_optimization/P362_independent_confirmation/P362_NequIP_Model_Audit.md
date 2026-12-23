# P358 模型身份

实际运行安装为 NequIP 0.17.1、torch 2.9.0+cu128、e3nn 0.6.0、ASE 3.29.0、matscipy 1.2.0。P96 冻结精修用 OAM-S 0.1，SHA256 为 19ace91e7fc1a2eaf457628db25b32935948b5fe29ea28f516e81bf531660c0b。本地独立复核来自同一 archive 的预 freeze 可见子模块和官方 ASE loader freeze 之后的执行入口。晶体实测再次保留 44/44 个档案 CIF 的 SHA。

原归档 metadata 是 float32 模型（allow_tf32=0），实际输出 E、F、stress 为 float64，不能用输出 dtype 推断张量积 dtype。共 89 种 element type，实际 matscipy 周期 cutoff 4.5 Å，8 个径向 Bessel 分量，球谐 lmax=1、component normalization、内部实际标签 0e+1e。模型有 2 个 conv，将 ZBL pair potential 加入每原子能量再归约。训练原始计算精度和损失配置没有从此 archive 验证。 [配置](../P358_nequip_source_and_runtime_audit/P358_Model_Config.yaml) · [编译源文件](../model_source/oam_s_torchscript) · [量级与张量](../P358_nequip_source_and_runtime_audit/P358_Shape_Statistics.csv)

两层径向核使用每边外部权重，e3nn shared_weights/internal_weights 均 false。第一层 32×0e 到 32×0e+32×1e，共 64 权重槽。第二层 128×0e+64×1e 到两个 scalar block（128 和 64 维），共 192 权重槽。第二层含实际 SC tensor product 残差，需保留。球谐有 0e/1e；外部物理 O(3) 表现由旋转、反演和力协变实测核对。 [逐路径](../P358_nequip_source_and_runtime_audit/P358_Irrep_Configuration.csv)
