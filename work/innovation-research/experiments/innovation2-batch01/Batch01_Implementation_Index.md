# 实现入口

|目录|类型|领域|实现|检查|启动|协议|
|---|---|---|---|---|---|---|
|[I01](I01/README.md)|quality|Attention|[子空间门控注意力 Gated Subspace Attention](I01/algorithm.py)|[测试](I01/test.py)|[运行](I01/run.py)|[配置](I01/config.json)|
|[I02](I02/README.md)|quality|Attention|[词类平衡原型注意力 Typed Prototype Cross-Attention](I02/algorithm.py)|[测试](I02/test.py)|[运行](I02/run.py)|[配置](I02/config.json)|
|[I03](I03/README.md)|quality|混合模块|[双线性读出 Bilinear Interaction Head](I03/algorithm.py)|[测试](I03/test.py)|[运行](I03/run.py)|[配置](I03/config.json)|
|[I04](I04/README.md)|quality|混合模块|[一致性投票胶囊 Agreement Capsules](I04/algorithm.py)|[测试](I04/test.py)|[运行](I04/run.py)|[配置](I04/config.json)|
|[I05](I05/README.md)|quality|混合模块|[词类共享尺度的方向适配 Type-Tied Directional Readout](I05/algorithm.py)|[测试](I05/test.py)|[运行](I05/run.py)|[配置](I05/config.json)|
|[I06](I06/README.md)|quality|损失|[边内困难度损失 Edge Block Risk](I06/algorithm.py)|[测试](I06/test.py)|[运行](I06/run.py)|[配置](I06/config.json)|
|[I07](I07/README.md)|quality|损失|[尾部组成风险 Tail Composition Risk](I07/algorithm.py)|[测试](I07/test.py)|[运行](I07/run.py)|[配置](I07/config.json)|
|[I08](I08/README.md)|quality|损失|[三轴边际似然 Axis Marginal Likelihood](I08/algorithm.py)|[测试](I08/test.py)|[运行](I08/run.py)|[配置](I08/config.json)|
|[I09](I09/README.md)|quality|自监督|[读出缺失通道去噪 Interleaved Latent Inpainting](I09/algorithm.py)|[测试](I09/test.py)|[运行](I09/run.py)|[配置](I09/config.json)|
|[I10](I10/README.md)|quality|自监督|[同语法位置对比 Role-Matched Contrast](I10/algorithm.py)|[测试](I10/test.py)|[运行](I10/run.py)|[配置](I10/config.json)|
|[I11](I11/README.md)|speed|加速|[提示末层依赖裁剪 Last-Block Prompt Liveness](I11/algorithm.py)|[测试](I11/test.py)|[运行](I11/run.py)|[配置](I11/config.json)|
|[I12](I12/README.md)|speed|加速|[联合缓存写入 Joint KV Scatter](I12/algorithm.py)|[测试](I12/test.py)|[运行](I12/run.py)|[配置](I12/config.json)|
|[I13](I13/README.md)|search|搜索|[读出子网分布搜索 Cross-Entropy Subnetwork Search](I13/algorithm.py)|[测试](I13/test.py)|[运行](I13/run.py)|[配置](I13/config.json)|
|[I14](I14/README.md)|search|搜索|[奇异方向贪心追踪 Singular Residual Pursuit](I14/algorithm.py)|[测试](I14/test.py)|[运行](I14/run.py)|[配置](I14/config.json)|
|[I15](I15/README.md)|reliability|可靠性|[声明径向风险核 Prompt RBF Critic](I15/algorithm.py)|[测试](I15/test.py)|[运行](I15/run.py)|[配置](I15/config.json)|
|[I16](I16/README.md)|reliability|可靠性|[声明共享权重集成 Prompt Shared Ensemble](I16/algorithm.py)|[测试](I16/test.py)|[运行](I16/run.py)|[配置](I16/config.json)|
|[I17](I17/README.md)|reliability|可靠性|[声明二阶风险分解 Prompt Factorized Interactions](I17/algorithm.py)|[测试](I17/test.py)|[运行](I17/run.py)|[配置](I17/config.json)|
|[I18](I18/README.md)|quality|检索|[残差原型记忆 Residual Prototype Memory](I18/algorithm.py)|[测试](I18/test.py)|[运行](I18/run.py)|[配置](I18/config.json)|
|[I19](I19/README.md)|quality|表示|[多尺度差分幅度 Haar Detail Readout](I19/algorithm.py)|[测试](I19/test.py)|[运行](I19/run.py)|[配置](I19/config.json)|
|[I20](I20/README.md)|quality|表示|[冗余奇偶码词典 Parity-Coded Vocabulary](I20/algorithm.py)|[测试](I20/test.py)|[运行](I20/run.py)|[配置](I20/config.json)|

[公共接口](src/core.py)　[真实隐藏态](src/data.py)　[训练](src/fit.py)　[验证器](src/risk.py)　[候选](src/screen.py)　[上线](src/live.py)　[配对评价](src/assess.py)
