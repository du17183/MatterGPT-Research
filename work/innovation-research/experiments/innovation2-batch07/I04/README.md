## Batch07-I04　多层偏置更新 BitFit

Ben-Zaken 等（2021）[BitFit: Simple Parameter-efficient Fine-tuning for Transformer-based Masked Language-models](https://arxiv.org/pdf/2106.10199)

第二至五层分别学习每塔的查询、值和前馈输出偏移，不改原矩阵。通用偏置微调对照，参数量少，无法单凭已有方法迁移认定原创。
首个实测变化在第 2 层。新增参数 12288，验证 NLL 0.420782。两套筛查带改变 21/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I04/test.py 或 python -B I04/run.py cuda。所需输入见批次复现命令。
