## Batch11-I07　通路间距保持目标

Mao 等（2019）[Mode Seeking Generative Adversarial Networks for Diverse Image Synthesis](https://arxiv.org/pdf/1903.05628)

对同一条件向量的六种潜码干预，鼓励瓶颈回写距离与码间距成比例。在中层条件位置估计响应，无对抗网络，无额外生成。分支差异可能被后层抵消。
首个实测变化在第 4 层。新增参数 24744，验证 NLL 0.519594。两套筛查带改变 6/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I07/test.py 或 python -B I07/run.py cuda。所需输入见批次复现命令。
