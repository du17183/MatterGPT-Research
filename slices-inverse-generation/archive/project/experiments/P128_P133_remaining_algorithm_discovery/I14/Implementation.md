# I14 实现和验证

【已直接核查】CPU 执行。设计和运行代码入口放在本轮独立目录。数值前置见

    {"train": {"maximum_analytic_cycle_residual_A": 3.6637359812630166e-15, "graphs_with_independent_edge_cycle_rows": 1939}, "validation": {"maximum_analytic_cycle_residual_A": 1.7763568394002505e-15, "graphs_with_independent_edge_cycle_rows": 375}}

[入口](../src/campaign.py) · [统一评价](../src/fit.py) · [逐方向机器回执](result.json)。
