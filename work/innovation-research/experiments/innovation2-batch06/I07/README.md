## Batch06-I07　查询键长度校正 QK-Norm Bridge

Henry 等（2020）[Query-Key Normalization for Transformers](https://arxiv.org/pdf/2010.04245)

第四层逐头混合原向量及学习尺度的单位查询和键。在点积前柔性校正长度，未屏蔽任何合法词。可能损失置信信息。
首个实测变化在第 4 层。新增参数 32，验证 NLL 0.422786。两套筛查带改变 4/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I07/test.py 或 python -B I07/run.py cuda。所需输入见批次复现命令。
