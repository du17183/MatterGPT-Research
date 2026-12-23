## Batch08-I09　双塔配对辨识

Devlin 等（2018）[BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding](https://arxiv.org/pdf/1810.04805)

训练时池化第四层有效状态，区分同一样本的条件塔与批内错位的塔。借用成对一致性目标，不传入未来状态，异组成负对未必能排除捷径。
首个实测变化在第 4 层。新增参数 25625，验证 NLL 0.422573。两套筛查带改变 9/48 个入槽位置上的文本。DIAGNOSTIC_ONLY。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I09/test.py 或 python -B I09/run.py cuda。所需输入见批次复现命令。
