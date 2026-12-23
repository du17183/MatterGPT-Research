## Batch08-I04　并联 FFN 旁支

Chowdhery 等（2022）[PaLM: Scaling Language Modeling with Pathways](https://arxiv.org/pdf/2204.02311)

第四层用注意力之前的输入再算并行 FFN，并学习替代原串联增量的比例。改变计算图的依赖关系，原型保留两次 FFN 计算。
首个实测变化在第 4 层。新增参数 1024，验证 NLL 0.422734。两套筛查带改变 5/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I04/test.py 或 python -B I04/run.py cuda。所需输入见批次复现命令。
