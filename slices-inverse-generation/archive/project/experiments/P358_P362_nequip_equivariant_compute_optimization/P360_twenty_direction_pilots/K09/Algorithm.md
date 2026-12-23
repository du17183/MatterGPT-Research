# K09 逐位可逆保存张量压缩

仅当 fp16 往返相等且 signed-zero 不变，才打包 FP32 保存张量。强参照为 同原生计算图与保存钩子计数。适用范围为 CPU实际保存和恢复。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[AOT](https://docs.pytorch.org/docs/main/user_guide/torch_compiler/torch.compiler_backward.html) · [Autograd](https://docs.pytorch.org/docs/main/notes/autograd.html) · [AOT_source](https://github.com/pytorch/pytorch/blob/main/torch/_functorch/aot_autograd.py)
