## Batch11-I16　边相位轮转状态

Yu 等（2023）[MEGABYTE: Predicting Million-byte Sequences with Multiscale Transformers](https://arxiv.org/pdf/2305.07185)

每完成一条边推进一次状态机，每条通路有不同初始相位，使用共享状态表写入。参考分组时标，不训练新的局部模型，不进行未来边数分类。
首个实测变化在第 4 层。新增参数 3072，验证 NLL 0.519775。两套筛查带改变 18/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I16/test.py 或 python -B I16/run.py cuda。所需输入见批次复现命令。
