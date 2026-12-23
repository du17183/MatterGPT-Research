# 20 个入口

[封存协议](config/protocol.json) · [执行次序](config/selected.json) · [统计脚本](src/verify.py) · [逐项实测](Batch05_Experiment_Results.csv)

|ID|模块|实现|CPU|参数|结果|
|---|---|---|---|---|---|
|I01|跨头双投影 Talking-Heads Readout|[源码](I01/algorithm.py)|[测试](I01/test.py)|[配置](I01/config.json)|[记录](I01/record.json)|
|I02|双轴读出 Axial Readout|[源码](I02/algorithm.py)|[测试](I02/test.py)|[配置](I02/config.json)|[记录](I02/record.json)|
|I03|加乘门控 Arithmetic Readout|[源码](I03/algorithm.py)|[测试](I03/test.py)|[配置](I03/config.json)|[记录](I03/record.json)|
|I04|收缩平衡层 Contractive Refinement|[源码](I04/algorithm.py)|[测试](I04/test.py)|[配置](I04/config.json)|[记录](I04/record.json)|
|I05|置换块矩阵 Monarch Channel Mixer|[源码](I05/algorithm.py)|[测试](I05/test.py)|[配置](I05/config.json)|[记录](I05/record.json)|
|I06|语法角色梯度投影 Role PCGrad|[源码](I06/algorithm.py)|[测试](I06/test.py)|[配置](I06/config.json)|[记录](I06/record.json)|
|I07|双扰动一致性 Dual-Pass R-Drop|[源码](I07/algorithm.py)|[测试](I07/test.py)|[配置](I07/config.json)|[记录](I07/record.json)|
|I08|符号动量更新 Sign Momentum|[源码](I08/algorithm.py)|[测试](I08/test.py)|[配置](I08/config.json)|[记录](I08/record.json)|
|I09|停止梯度双视图 Stop-Gradient Siamese Head|[源码](I09/algorithm.py)|[测试](I09/test.py)|[配置](I09/config.json)|[记录](I09/record.json)|
|I10|替换词鉴别 Replaced-Token Auxiliary|[源码](I10/algorithm.py)|[测试](I10/test.py)|[配置](I10/config.json)|[记录](I10/record.json)|
|I11|按需捕获与状态恢复 Transactional Bucket Capture|[源码](I11/algorithm.py)|[测试](I11/test.py)|[配置](I11/config.json)|[记录](I11/record.json)|
|I12|跨层缓存地址公共式提升 Cross-Layer KV Address Hoist|[源码](I12/algorithm.py)|[测试](I12/test.py)|[配置](I12/config.json)|[记录](I12/record.json)|
|I13|潜分支最大后验分配 Latent Expert Decoder|[源码](I13/algorithm.py)|[测试](I13/test.py)|[配置](I13/config.json)|[记录](I13/record.json)|
|I14|最短加权码树解码 Huffman Mass Decoder|[源码](I14/algorithm.py)|[测试](I14/test.py)|[配置](I14/config.json)|[记录](I14/record.json)|
|I15|多实例前缀危险率 Noisy-OR Prefix Risk|[源码](I15/algorithm.py)|[测试](I15/test.py)|[配置](I15/config.json)|[记录](I15/record.json)|
|I16|逐词形状函数 Neural Additive Risk|[源码](I16/algorithm.py)|[测试](I16/test.py)|[配置](I16/config.json)|[记录](I16/record.json)|
|I17|缺席词证据 Bernoulli Absence Critic|[源码](I17/algorithm.py)|[测试](I17/test.py)|[配置](I17/config.json)|[记录](I17/record.json)|
|I18|乘积键专家检索 Product-Key Experts|[源码](I18/algorithm.py)|[测试](I18/test.py)|[配置](I18/config.json)|[记录](I18/record.json)|
|I19|三值残差编码 Ternary Residual|[源码](I19/algorithm.py)|[测试](I19/test.py)|[配置](I19/config.json)|[记录](I19/record.json)|
|I20|词面子串共享 Subword Logit Tying|[源码](I20/algorithm.py)|[测试](I20/test.py)|[配置](I20/config.json)|[记录](I20/record.json)|
