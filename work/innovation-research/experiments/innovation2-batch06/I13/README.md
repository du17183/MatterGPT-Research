## Batch06-I13　正特征核路径 Positive-Kernel Path

Katharopoulos 等（2020）[Transformers are RNNs: Fast Autoregressive Transformers with Linear Attention](https://arxiv.org/pdf/2006.16236)

第五层用 ELU+1 映射查询与键，归一化正特征点积后聚合历史值。显式计算因果矩阵以核对算法，不声称线性推理复杂度。
首个实测变化在第 5 层。新增参数 528，验证 NLL 0.422838。两套筛查带改变 6/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I13/test.py 或 python -B I13/run.py cuda。所需输入见批次复现命令。
