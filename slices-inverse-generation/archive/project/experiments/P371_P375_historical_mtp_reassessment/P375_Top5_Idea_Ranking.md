# Top 5 CPU 可行性

| 优先级 | 设计与伪代码 | 实测及边界 |
|---|---|---|
| 1 **M01** | 对每个合法 a，从 s 计算 s1=advance(s,a)，以 p(a given s) 为权重累加 masked_p1(s1)，再用 top-4 重算。 | 16 个 P45 真实训练前缀，均为第二端点引用相位。H2 与参考 TV 中位 0.03588，最大 0.34005。top-4 实测 TV 最大 0.00435，最小保留质量 0.99071，全部满足逐点误差界。诊断采用局部温度 1 全合法 softmax，端点收益未测。[源码](src/mtp_probe.py) · [逐点分布](evidence/two_step_marginal.json) |
| 2 **S01** | 按 estimated_cost 扣信用，FIFO 派发，消费端完成后释放。单超额对象仅在队列空时入队。 | P351 12 个真实 CPU 开发耗时，采用两套模拟到达和工时估计，对比固定计数。峰值排队估算工作 5.175、4.900 分别降为 2.825，完成时间在各配对里一致。单个超额任务可以超过 1.8 名义信用。真实跨阶段性能未测。[源码](src/bounds_pilots.py) · [回放结果](evidence/top5_dispatch.csv) |
| 3 **N01** | 遍历所需的矩阵块，只算所需 Gram 项，按原顺序写回，逐位比较稠密 BLAS 后切片。 | 36/36 开发矩阵及 324/324 重复精确，最大工作数组估算 115200→8232 B。局部中位 5.19→9.33 µs，另一种 einsum 36 项均未按位匹配。收益仅工作数组，运行时间反而上升。[源码](src/numeric_probe.py) · [全量结果](evidence/top5_numeric_probe.csv) |
| 4 **T01** | 若合法集合是单例则输出该强制词，否则消耗一个显式词。推进状态使用原始逐词预算，保留 EOS。 | 64/64 P45 开发序列按位恢复，306/5754 token 可隐式表示（5.32%）。非法尾词拒绝。当前没有模型计算省时证据。[源码](src/singleton_codec.py) · [逐序列](evidence/top5_singleton_codec.csv) |
| 5 **R01** | 遍历允许编辑及其覆盖集合，对 covered ∪ footprint 更新最小编辑数，和集合穷举及宽松下界对比。 | 归档 P190 动作允许的 21 组与穷举全一致，较原下界增量 0/21，当前动作合同 STOP。[源码](src/bounds_pilots.py) · [逐例](evidence/top5_repair_bounds.csv) |

三 Seed、GPU、真实自由生成及新评估均未运行。
