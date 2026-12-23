## Batch07-I08　输入嵌入噪声 NEFTune

Jain 等（2023）[NEFTune: Noisy Embeddings Improve Instruction Finetuning](https://arxiv.org/pdf/2310.05914)

训练时对含条件位的两路输入嵌入加入长度归一的均匀独立噪声，梯度进入中间适配器。区别于输出态对抗梯度，不在生成时扰动 Token。弱属性可能被噪声淹没。
首个实测变化在第 4 层。新增参数 24600，验证 NLL 0.422570。两套筛查带改变 3/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I08/test.py 或 python -B I08/run.py cuda。所需输入见批次复现命令。
