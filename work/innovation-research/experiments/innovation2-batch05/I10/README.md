## Batch05-I10　替换词鉴别 Replaced-Token Auxiliary

领域为自监督。Clark 等（2020）[ELECTRA: Pre-training Text Encoders as Discriminators Rather Than Generators](https://arxiv.org/pdf/2003.10555)

假设　强似然的错误词难识别。

实现　训练时用当前分布替换教师目标，检测替换结果是否真实改变。

计算　L=CE+0.1·BCE(判别分数,词有变化)。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　不用编辑已生成候选，不送入未来 Token，不加第二个在线模型。

风险　辅助任务可能学习频率偏差。

实测　生成初筛 STOP。验证 NLL 0.42676 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I10/test.py 或 python -B I10/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
