# 复用来源

Batch04 提供原训练分区冻结因果状态与历史前缀标签，以及统一训练、初筛和统计驱动的初版。W05 DeviceLoop、W08 原生校验、既有 s0n6g1 路由、W48 auto、W49 S2 分别按封存配置调用。W41 的 c2、quotient、match_job 用于独立检查。训练态缓存仅供读出和辅助目标拟合，真实解码从原 checkpoint 开始。计时口径直接调用 W37 引用的 W07 评分器，再按交付记录独立复核。依赖哈希见 config/archived.sha256 与 config/run.sha256。
