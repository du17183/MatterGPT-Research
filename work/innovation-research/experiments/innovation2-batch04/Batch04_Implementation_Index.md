# 实现入口

|目录|类型|领域|实现|检查|启动|协议|
|---|---|---|---|---|---|---|
|[I01](I01/README.md)|quality|Attention|[差分注意力 Differential Channel Attention](I01/algorithm.py)|[测试](I01/test.py)|[运行](I01/run.py)|[配置](I01/config.json)|
|[I02](I02/README.md)|quality|Attention|[单纯形稀疏注意力 Simplex Projection Attention](I02/algorithm.py)|[测试](I02/test.py)|[运行](I02/run.py)|[配置](I02/config.json)|
|[I03](I03/README.md)|quality|Module|[梯度分域低秩读出 Split-Gradient LoRA](I03/algorithm.py)|[测试](I03/test.py)|[运行](I03/run.py)|[配置](I03/config.json)|
|[I04](I04/README.md)|quality|Hybrid|[深度卷积极值融合 Depthwise Extremum Fusion](I04/algorithm.py)|[测试](I04/test.py)|[运行](I04/run.py)|[配置](I04/config.json)|
|[I05](I05/README.md)|quality|Module|[正弦递归读出 Iterated Sine Readout](I05/algorithm.py)|[测试](I05/test.py)|[运行](I05/run.py)|[配置](I05/config.json)|
|[I06](I06/README.md)|quality|Loss|[困难位置配分损失 Hard-Position Partition Penalty](I06/algorithm.py)|[测试](I06/test.py)|[运行](I06/run.py)|[配置](I06/config.json)|
|[I07](I07/README.md)|quality|Loss|[边端点软对齐 Soft Endpoint Assignment](I07/algorithm.py)|[测试](I07/test.py)|[运行](I07/run.py)|[配置](I07/config.json)|
|[I08](I08/README.md)|quality|Loss|[角色校准矩 Role Calibration Moment](I08/algorithm.py)|[测试](I08/test.py)|[运行](I08/run.py)|[配置](I08/config.json)|
|[I09](I09/README.md)|quality|SSL|[跨位置隐态预见 Delayed State Prediction](I09/algorithm.py)|[测试](I09/test.py)|[运行](I09/run.py)|[配置](I09/config.json)|
|[I10](I10/README.md)|quality|SSL|[切空间对抗增强 Tangent Adversarial Training](I10/algorithm.py)|[测试](I10/test.py)|[运行](I10/run.py)|[配置](I10/config.json)|
|[I11](I11/README.md)|speed|Speed|[跨进程导入依赖裁剪 Multi-Process Import Cut](I11/algorithm.py)|[测试](I11/test.py)|[运行](I11/run.py)|[配置](I11/config.json)|
|[I12](I12/README.md)|speed|Speed|[因果掩码块查表 Causal Tile Bank](I12/algorithm.py)|[测试](I12/test.py)|[运行](I12/run.py)|[配置](I12/config.json)|
|[I13](I13/README.md)|search|Search|[凸线搜索读出 Likelihood Line Search](I13/algorithm.py)|[测试](I13/test.py)|[运行](I13/run.py)|[配置](I13/config.json)|
|[I14](I14/README.md)|search|Search|[置信上界通道删减 UCB Block Removal](I14/algorithm.py)|[测试](I14/test.py)|[运行](I14/run.py)|[配置](I14/config.json)|
|[I15](I15/README.md)|reliability|Verifier|[前缀谱风险 Spectral Prefix Critic](I15/algorithm.py)|[测试](I15/test.py)|[运行](I15/run.py)|[配置](I15/config.json)|
|[I16](I16/README.md)|reliability|Verifier|[收缩判别校正 Shrunk Density Critic](I16/algorithm.py)|[测试](I16/test.py)|[运行](I16/run.py)|[配置](I16/config.json)|
|[I17](I17/README.md)|reliability|Verifier|[输入梯度正则敏感性 Jacobian Critic](I17/algorithm.py)|[测试](I17/test.py)|[运行](I17/run.py)|[配置](I17/config.json)|
|[I18](I18/README.md)|quality|Representation|[隐通道相关表示 Channel Autocorrelation](I18/algorithm.py)|[测试](I18/test.py)|[运行](I18/run.py)|[配置](I18/config.json)|
|[I19](I19/README.md)|quality|Retrieval|[训练态近邻投票 Nearest-State Vote](I19/algorithm.py)|[测试](I19/test.py)|[运行](I19/run.py)|[配置](I19/config.json)|
|[I20](I20/README.md)|quality|Representation|[周期平移轴对词表 Axis-Pair Codebook](I20/algorithm.py)|[测试](I20/test.py)|[运行](I20/run.py)|[配置](I20/config.json)|

[公共接口](src/core.py)　[真实隐藏态](src/data.py)　[训练](src/fit.py)　[验证器](src/risk.py)　[候选](src/screen.py)　[上线](src/live.py)　[配对评价](src/assess.py)
