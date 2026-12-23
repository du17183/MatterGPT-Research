# I13 实现和验证

【已直接核查】CPU 执行。设计和运行代码入口放在本轮独立目录。数值前置见

    {"validation_n": 375, "fraction_with_changed_registration": 0.0, "validation_oracle_rms_gain": 0.0, "upper_rms_gain": 0.0023090954354488117, "upper_changed_fraction": 0.0026666666666666666, "timed_out_validation": 1, "timed_out_training": 8, "max_witnesses": 64, "stop_reason": "未认证到满足 1% 误差改善和 3% 覆盖的精确见证"}

[入口](../src/campaign.py) · [统一评价](../src/fit.py) · [逐方向机器回执](result.json)。
