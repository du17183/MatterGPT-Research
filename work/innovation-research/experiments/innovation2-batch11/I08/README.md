## Batch11-I08　深层恢复早期分支身份

Chen 等（2016）[InfoGAN: Interpretable Representation Learning by Information Maximizing Generative Adversarial Nets](https://arxiv.org/pdf/1606.03657)

第四层注入学习向量，第六层用池化状态恢复通路编号，部署移去预测头。候选号独立于真值，和真实结构模式条件化不同，可能只记住身份。
首个实测变化在第 4 层。新增参数 30750，验证 NLL 0.519540。两套筛查带改变 15/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I08/test.py 或 python -B I08/run.py cuda。所需输入见批次复现命令。
