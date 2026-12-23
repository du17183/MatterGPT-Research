## Batch07-I05　随机适配器重组 AdaMix

Wang 等（2022）[AdaMix: Mixture-of-Adaptations for Parameter-efficient Model Tuning](https://arxiv.org/pdf/2205.12410)

第四层训练期独立抽取下投影和上投影，推理分别均值合并。不在候选上搜索，单次前向一对矩阵。小样本使专家训练不足。
首个实测变化在第 4 层。新增参数 49152，验证 NLL 0.422767。两套筛查带改变 1/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I05/test.py 或 python -B I05/run.py cuda。所需输入见批次复现命令。
