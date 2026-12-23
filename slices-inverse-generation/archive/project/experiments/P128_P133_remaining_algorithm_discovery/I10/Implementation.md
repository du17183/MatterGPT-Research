# I10 实现和验证

【已直接核查】CPU 执行。设计和运行代码入口放在本轮独立目录。数值前置见

    {"codecs": {"uniform": [{"rms": 0.007733839564025402, "occupancy": 117}, {"chart_rms": 0.06157448887825012, "occupancy": 50}], "vae": [{"rms": 0.009618841111660004, "occupancy": 98}, {"chart_rms": 0.03160553425550461, "occupancy": 54}], "local": [{"rms": 0.00589985866099596, "occupancy": 104}, {"chart_rms": 0.02253418043255806, "occupancy": 72}], "hierarchical": [{"rms": 0.007817206904292107, "occupancy": 93}, {"chart_rms": 0.03111650049686432, "occupancy": 51}]}, "stage1_rms": 0.01820187084376812, "qualified": ["uniform", "vae", "local", "hierarchical"]}

[入口](../src/campaign.py) · [统一评价](../src/fit.py) · [逐方向机器回执](result.json)。
