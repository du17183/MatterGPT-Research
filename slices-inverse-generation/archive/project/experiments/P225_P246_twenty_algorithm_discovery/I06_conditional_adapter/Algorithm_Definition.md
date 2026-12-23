# 算法定义

候选 ΔW(y)=A diag(hφ(y))B；本轮用低秩输出残差连通性简化核查。将真实 HyperNetwork 与等参数 LoRA 和固定 Adapter 对照。

强对照包括 预训练原始；LoRA；共享/每属性 Adapter；参数匹配 FiLM。

真实冻结 logits 上测试四个输入，尚无权重调制版本的自由生成和性能评估。
