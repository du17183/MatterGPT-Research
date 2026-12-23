## Batch08-I12　浅层选择深层专家

Shazeer 等（2017）[Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer](https://arxiv.org/pdf/1701.06538)

第二层产生四选二路由权重，控制第六层特征经过哪些专家回写。路由器与专家跨深度，原型用稠密张量执行，不声称加速。
首个实测变化在第 6 层。新增参数 124980，验证 NLL 0.422657。两套筛查带改变 8/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I12/test.py 或 python -B I12/run.py cuda。所需输入见批次复现命令。
