# P253 双属性标签

旧 P26-A 2,379 条的每条原始内嵌 CIF SHA256 与两属性数值均通过。本地历史划分 Train 1,903、Val 238、Test 238。形成能为 eV/atom、带隙为 eV。旧表数值与 P141 源审计逐条一致。逐 DFT 任务协议与修正仍为 TASK_METHOD_UNVERIFIED，确切任务和计算设置已核实数为 0。

本轮实际输入只用单一认证的 P195 CDVAE-MP20 快照。24,324 条有双属性及 CIF/序列/组别/组成联合认证。继承 P195 Train 19,508、Validation 2,368 和 Calibration 2,448。Z 标准化均来自冻结 Train。Calibration 只清点，未进入暖机或开发梯度。没有把旧 P26 不同表示的 CIF 文本哈希混号。

梯度结果限定为固定发布标签上的生成目标诊断。生成端点评价若执行依然是代理。

[逐行 CIF 与标签](P253_P26_A_label_identity.csv) · [分区及归一化](label_audit.json) · [P195 数据认证](../../P195_P199_property_conditioned_diffusion/data/data_receipt.json)
