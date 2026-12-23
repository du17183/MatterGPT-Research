## Batch11-I01　六路固定掩码的瓶颈网络

Gal 与 Ghahramani（2015）[A Theoretically Grounded Application of Dropout in Recurrent Neural Networks](https://arxiv.org/pdf/1512.05287)

在第 4 层为六路抽取六张瓶颈单元可见表，每条全序列沿用一次固定抽样。借鉴时间一致 dropout，未改变注意力允许边。与训练时随机失活后推理取平均不同。
首个实测变化在第 4 层。新增参数 24600，验证 NLL 0.519585。两套筛查带改变 5/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I01/test.py 或 python -B I01/run.py cuda。所需输入见批次复现命令。
