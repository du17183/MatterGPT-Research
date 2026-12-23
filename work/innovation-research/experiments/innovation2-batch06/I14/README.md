## Batch06-I14　多尺度指数记忆 Multi-Pole History

Ma 等（2022）[Mega: Moving Average Equipped Gated Attention](https://arxiv.org/pdf/2209.10655)

第五层按每头可学习衰减生成历史值的因果指数均值，当前查询控制读取强度。未替换缓存。对长程稀有事件可能过度遗忘。
首个实测变化在第 5 层。新增参数 4120，验证 NLL 0.423204。两套筛查带改变 16/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I14/test.py 或 python -B I14/run.py cuda。所需输入见批次复现命令。
