# 完整性复核

实测验证了 4,608 个合法前缀、480 项单变换、6 件历史 I16 重演文件、全部冻结模型和后端输入锁。4,608 行分母中，每个 Train/Validation 结构都有四相位。Validation 只相对于当前训练划分是未见组成，P195 历史上已作模型监测。不能称为独立确认。

新前缀的 E/P/S 剩余数全非负。换成相同最终预测再减已知部分量不会改变绝对误差，必须从不同的训练约束验证剩余目标的贡献，而非从指标平移声称收益。本轮未训练。

[剩余量覆盖](../P247_i16_reproduction_and_prefix_audit/P247_Residual_Label_Support.json) · [验证脚本](../src/verify_p250.py) · [日志](../logs/verify_p250.log)
