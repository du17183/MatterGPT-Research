# 15 臂真实参数更新

【已直接核查】 [参数变化](P146A_training_audit/P146A_Parameter_Update_Analysis.csv)由初始与实际末次 checkpoint 的 L₂ 相对量及不同值数量计算，同时拆出 embedding、属性/晶系条件、attention、FFN、head 与新增模块。主干比例范围 0.00595551–0.0225566。属性效应另按输入列 [逐参数拆开](P146A_training_audit/per_projector_parameter_deltas.csv)。两条属性输入列实际均发生更新。T02 三种辅助头的起点按原生模型构造与固定 CPU RNG 顺序复建，保存中没有单独初始辅助权重。

【已直接核查】 原训练入口将 core.parameters() 传给 AdamW，15 臂记录的有限非零 global gradient 与权重变化支持端到端更新。T01/T03 无额外训练头，T02 通过模型状态分别核验。历史为参数 FP32、CUDA BF16 autocast，源码无 GradScaler 跳步分支。参数范数已排除静态因果 attention mask，断言其值保持逐位一致。原始优化器状态与逐层逐步梯度未保存，日志不能重建每步单模块梯度。无 LoRA。最终评价权重与最小验证 NLL 的实际选中 SHA 一致。
