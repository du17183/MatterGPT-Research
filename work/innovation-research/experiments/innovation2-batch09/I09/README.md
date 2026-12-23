## Batch09-I09　边进度估计

Takase 与 Okazaki（2019）[Positional Encoding to Control Output Sequence Length](https://arxiv.org/pdf/1904.07418)

由有效隐藏态预测完整边累计进度的八分位区间，分母仅在训练阶段出现。采用相对进度监督，不要求推理知道总长，容易依赖绝对位置。
首个实测变化在第 4 层。新增参数 28704，验证 NLL 0.422571。两套筛查带改变 8/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I09/test.py 或 python -B I09/run.py cuda。所需输入见批次复现命令。
