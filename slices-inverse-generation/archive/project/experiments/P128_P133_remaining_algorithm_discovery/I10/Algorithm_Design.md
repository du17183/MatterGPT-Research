# I10 量化几何 Token

训练折分别建坐标和晶胞的 128 档码本。比较均匀/随机网格、VQ 自编码解码字典、局部残差 K-means 以及 16×8 的逐层残差码本。校准真值仅用于 Oracle 精度上限，后续预测只读原生输入，量化头与连续回归主干分离。

[分方向先验](Experiment_Protocol.md) · [共同指标](../Experiment_Protocol.md)。
