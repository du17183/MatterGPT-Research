# D4 同组成集合选择

对给定组成和形成能目标 $e^*$，以 C2 或 C0 的 $K$ 个候选为池。原 P0（NequIP-OAM-L）误差为 $a_i=\lvert\hat e_i-e^*\rvert$，质量分为 $q_i=\exp(-a_i/0.35)$。D2 按（合理优先、分数可用优先、分数降序、draw 索引升序）取前 $R$。D4 的可行集 $F$ 要求合理 CIF、有限评分、可用结构指纹、$a_i\le0.35\ \mathrm{eV/atom}$。续选距离 $d_{ij}$ 来自冻结结构指纹。E3 去重在评价时计算，D4 可以选中同一 E3 簇的多个候选。

    ranked ← D2 排序
    good ← 过滤后的候选，保持 ranked 顺序
    S ← 空列表
    若 good 非空，先选 good[0]
    当 S 的长度小于 R
      若有未选的 good 候选
        选最大 (到 S 的最小距离, 质量分, -draw 索引) 的候选
      否则
        选 ranked 中第一个未选候选
      加入 S，记录锚点、MaxMin 或回退
    输出恰好 R 个槽，记录无效端点和重复

过滤用于确定优先池。回退可以填未过过滤项或无效项，填满率与合格率分别报告。D4 的选择使用 P0，无需访问 ALIGNN 报告标签。两个代理的材料训练数据可能重叠。MaxMin 属于已有 farthest-first 策略。本文的任务设计由固定组成、质量阈值、质量锚点、晶体结构指纹、回退和同池对照组成。

[质量评分、指纹及有效](../P111_diversity_preserving_generation/src/metrics111.py) · [精确候选排序和回退](../P111_diversity_preserving_generation/src/select111.py#L13)。
