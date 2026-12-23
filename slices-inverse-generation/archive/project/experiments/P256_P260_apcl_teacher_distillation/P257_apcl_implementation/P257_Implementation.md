# APCL 实现与合同

模型仍为原 MatterGPT，两属性输入与输出不变。冻结 C2 逐 Token 构造允许集，只用已经消费的前缀。普通 CE、合法 CE 及两个方向一致的 KL 在独立损失函数计算。提前采集共同的 REF logits，在需要它的训练臂只读复用。缓存 FLOPs 同时记录共享一次与各臂独立成本。输出不附加可学习参数。

检查两端点损失、只改非法 logits 的 Full/Legal KL、有限差分、非合法真值明确拒绝、padding 零梯度及真实 EOS。小样本 32 和 128 个真实结构的过拟合曲线分别保存。实际结果见机器收据。所有快照保存在新目录。

[源码](../src/apcl.py) · [真实前缀接口](../src/attribution.py) · [数学检查](P257_KL_Correctness.csv) · [C2 检查](P257_C2_State_Correctness.csv)
