## Batch06-I11　历史值时移 Temporal Shift

Peng 等（2023）[RWKV: Reinventing RNNs for the Transformer Era](https://arxiv.org/pdf/2305.13048)

第五层查询与上一时间步第四层值之间逐通道插值。借用时间混合，不替换整体注意力。跨层坐标系可能不对齐。
首个实测变化在第 5 层。新增参数 1024，验证 NLL 0.422668。两套筛查带改变 8/48 个入槽位置上的文本。DIAGNOSTIC_ONLY。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I11/test.py 或 python -B I11/run.py cuda。所需输入见批次复现命令。
