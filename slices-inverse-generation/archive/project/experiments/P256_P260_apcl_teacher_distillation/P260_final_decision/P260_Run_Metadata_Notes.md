# 生成身份补记

主试验复用 P225 锁定采样入口。原始日志中固定的 step 字段不适用于 A0F 或 I18，真实更新数以模型 SHA 对应的训练收据为准。响应诊断入口的原始 sampling_seed 字段是配对标识，随机数实际来自冻结 ar.generate 的 Torch 种子派生。三个身份 CSV 保留原字段并逐请求补记实际步数、权重和种子。原始日志与 SHA 仍完整保留。这两处记录问题不改变参与推理的实际权重、随机流、配对或统计结果。

[P258 主试验](P260_apcl_Run_Identities.csv) · [I18 主试验](P260_teacher_Run_Identities.csv) · [属性干预](P260_response_Run_Identities.csv)
