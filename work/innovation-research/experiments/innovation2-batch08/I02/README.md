## Batch08-I02　前馈乘法门

Shazeer（2020）[GLU Variants Improve Transformer](https://arxiv.org/pdf/2002.05202)

第五层 12 维瓶颈投影形成输入相关的 SiLU 门，乘入 2048 维原 GELU 激活。检验中间特征的竞争，保留原 FFN，不能声称复现整套 SwiGLU。
首个实测变化在第 5 层。新增参数 30732，验证 NLL 0.422766。两套筛查带改变 3/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I02/test.py 或 python -B I02/run.py cuda。所需输入见批次复现命令。
