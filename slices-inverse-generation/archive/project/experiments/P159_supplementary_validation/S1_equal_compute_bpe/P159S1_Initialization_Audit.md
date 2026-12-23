# 初始化身份

两档估算预算使用同一源训练轨迹上的锁定快照。每个 Seed 的共享主干根据原始张量字节串计算 SHA。BPE/事件的共同单原词嵌入由原词 ID 对齐初始化，BPE 合并词采用同标准差的独立初始化，输入和输出词表均 tied。近压缩 BPE 的新增词行单独计入总参数。[训练身份](../S7_final_decision/Training_Checkpoints.csv)
