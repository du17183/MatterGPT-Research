# I16 实现和验证

【已直接核查】CPU 执行。设计和运行代码入口放在本轮独立目录。数值前置见

    {"top10_squared_error": 0.31466516852378845, "top25_squared_error": 0.6363807916641235, "adjacent_pair_fraction": 0.027064464571124134, "random_expected_adjacent_fraction": 0.05573577420876735, "oracle_candidate_gain": 0.024067432982150416, "ceiling_uses_true_label": true, "stop_reason": "已训练残差的真实标签 Oracle 局部选择未达到 Stage 1 的 5% 改善"}

[入口](../src/campaign.py) · [统一评价](../src/fit.py) · [逐方向机器回执](result.json)。
