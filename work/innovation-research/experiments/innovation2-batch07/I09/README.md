## Batch07-I09　层间在线自蒸馏 Internal Distillation

Sanh 等（2019）[DistilBERT, a distilled version of BERT: smaller, faster, cheaper and lighter](https://arxiv.org/pdf/1910.01108)

训练中用停止梯度的末层分布给第四层附加 KL，对两者使用原冻结头进行对齐。不另训学生网络、不复用 W42 编辑器。中层未必适配末层投影。
首个实测变化在第 4 层。新增参数 24600，验证 NLL 0.422563。两套筛查带改变 3/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I09/test.py 或 python -B I09/run.py cuda。所需输入见批次复现命令。
