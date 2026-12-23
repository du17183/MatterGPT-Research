# 冻结运行链


MatterGPT P195 双属性条件输入进入 Transformer，然后由主 LM head 产生 183 个 logits；窗口 415。C2 接受当前请求和剩余步数，按合法支持选 Token，累积 SLICES 文本。原生终止验证 → P96 CIF 重建与几何检查 → P0/ALIGNN 代理 → E3 匹配 → D4 质量筛选和 MaxMin。D4 接受候选池，生成分布归因于其上游。

B0 是原始 MatterGPT，B1 是 MatterGPT+C2，B2 在本轮算法协议中记录为 C2+D4。历史 P107/P108 的 B0/B1/B2/B3 是调度器臂；其 B2 指连续活跃行调度。两套命名分别引用。
