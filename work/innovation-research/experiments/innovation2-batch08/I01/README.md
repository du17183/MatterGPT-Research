## Batch08-I01　RMS 与中心化通路差分

Zhang 与 Sennrich（2019）[Root Mean Square Layer Normalization](https://arxiv.org/pdf/1910.07467)

在第四层以按通道学习的 RMS 与 LayerNorm 差值，经冻结 QKV 矩阵同时修正三支。检验是否要保留被中心化丢掉的均值，不是全面替换归一化。
首个实测变化在第 4 层。新增参数 1024，验证 NLL 0.422781。两套筛查带改变 0/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I01/test.py 或 python -B I01/run.py cuda。所需输入见批次复现命令。
