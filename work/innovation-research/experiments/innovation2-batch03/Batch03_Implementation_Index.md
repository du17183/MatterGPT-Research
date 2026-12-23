# 实现入口

|目录|类型|领域|实现|检查|启动|协议|
|---|---|---|---|---|---|---|
|[I01](I01/README.md)|quality|Attention|[迭代联想注意力 Iterative Associative Attention](I01/algorithm.py)|[测试](I01/test.py)|[运行](I01/run.py)|[配置](I01/config.json)|
|[I02](I02/README.md)|quality|Attention|[柯西核头混合 Cauchy Kernel Attention](I02/algorithm.py)|[测试](I02/test.py)|[运行](I02/run.py)|[配置](I02/config.json)|
|[I03](I03/README.md)|quality|混合模块|[克罗内克通道适配 Kronecker Adapter](I03/algorithm.py)|[测试](I03/test.py)|[运行](I03/run.py)|[配置](I03/config.json)|
|[I04](I04/README.md)|quality|混合模块|[稀疏赢家神经头 K-Winner Residual](I04/algorithm.py)|[测试](I04/test.py)|[运行](I04/run.py)|[配置](I04/config.json)|
|[I05](I05/README.md)|quality|混合模块|[张量列车残差 Tensor-Train Residual](I05/algorithm.py)|[测试](I05/test.py)|[运行](I05/run.py)|[配置](I05/config.json)|
|[I06](I06/README.md)|quality|损失|[置信残差聚焦 Focal Residual Risk](I06/algorithm.py)|[测试](I06/test.py)|[运行](I06/run.py)|[配置](I06/config.json)|
|[I07](I07/README.md)|quality|损失|[原型几何漂移惩罚 Soft Gram Retention](I07/algorithm.py)|[测试](I07/test.py)|[运行](I07/run.py)|[配置](I07/config.json)|
|[I08](I08/README.md)|quality|损失|[端点累积分布风险 Endpoint CDF Risk](I08/algorithm.py)|[测试](I08/test.py)|[运行](I08/run.py)|[配置](I08/config.json)|
|[I09](I09/README.md)|quality|自监督|[次序自辨别 Relative Order Probe](I09/algorithm.py)|[测试](I09/test.py)|[运行](I09/run.py)|[配置](I09/config.json)|
|[I10](I10/README.md)|quality|自监督|[同角色半样本矩对齐 Split-Moment Matching](I10/algorithm.py)|[测试](I10/test.py)|[运行](I10/run.py)|[配置](I10/config.json)|
|[I11](I11/README.md)|speed|加速|[按输出需求裁剪能量求导 Output-Selective Energy Execution](I11/algorithm.py)|[测试](I11/test.py)|[运行](I11/run.py)|[配置](I11/config.json)|
|[I12](I12/README.md)|speed|加速|[基于支持上限的排序消除 Support-Bounded Top-K Elision](I12/algorithm.py)|[测试](I12/test.py)|[运行](I12/run.py)|[配置](I12/config.json)|
|[I13](I13/README.md)|search|搜索|[残差字典量化搜索 Residual Quantizer Search](I13/algorithm.py)|[测试](I13/test.py)|[运行](I13/run.py)|[配置](I13/config.json)|
|[I14](I14/README.md)|search|搜索|[行增量退火搜索 Vocabulary Row Annealing](I14/algorithm.py)|[测试](I14/test.py)|[运行](I14/run.py)|[配置](I14/config.json)|
|[I15](I15/README.md)|reliability|可靠性|[前缀序列扫描风险 GRU Histogram Critic](I15/algorithm.py)|[测试](I15/test.py)|[运行](I15/run.py)|[配置](I15/config.json)|
|[I16](I16/README.md)|reliability|可靠性|[局部卷积风险 Convolutional Eligibility Critic](I16/algorithm.py)|[测试](I16/test.py)|[运行](I16/run.py)|[配置](I16/config.json)|
|[I17](I17/README.md)|reliability|可靠性|[非对称风险预测 Asymmetric Eligibility Loss](I17/algorithm.py)|[测试](I17/test.py)|[运行](I17/run.py)|[配置](I17/config.json)|
|[I18](I18/README.md)|quality|表示|[协方差白化读出 Shrunk Whitening](I18/algorithm.py)|[测试](I18/test.py)|[运行](I18/run.py)|[配置](I18/config.json)|
|[I19](I19/README.md)|quality|检索|[符号哈希记忆 Hyperplane Hash Memory](I19/algorithm.py)|[测试](I19/test.py)|[运行](I19/run.py)|[配置](I19/config.json)|
|[I20](I20/README.md)|quality|表示|[双曲词典残差 Hyperbolic Prototype Readout](I20/algorithm.py)|[测试](I20/test.py)|[运行](I20/run.py)|[配置](I20/config.json)|

[公共接口](src/core.py)　[真实隐藏态](src/data.py)　[训练](src/fit.py)　[验证器](src/risk.py)　[候选](src/screen.py)　[上线](src/live.py)　[配对评价](src/assess.py)
