## Batch06-I09　内部激活重标定 IA3 Scaling

Liu 等（2022）[Few-Shot Parameter-Efficient Fine-Tuning is Better and Cheaper than In-Context Learning](https://arxiv.org/pdf/2205.05638)

第五层分别调节键、值及前馈扩张通道的幅值。同时进入 KV 和 MLP。通用高效适配对照。
首个实测变化在第 5 层。新增参数 6144，验证 NLL 0.422655。两套筛查带改变 2/48 个入槽位置上的文本。DIAGNOSTIC_ONLY。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I09/test.py 或 python -B I09/run.py cuda。所需输入见批次复现命令。
