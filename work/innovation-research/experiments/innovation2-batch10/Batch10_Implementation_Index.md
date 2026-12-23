# 实现索引

[主干和增量路径](src/backbone.py) · [同预算拟合](src/fit.py) · [实际生成](src/screen.py) · [配对核验](src/verify.py)

初筛失败标 SCREEN_STOP，过初筛但未赢得方向名额为 NOT_SELECTED，诊断组不可事后晋级。

|ID|名称|实现|配置|测试|记录|结果|
|---|---|---|---|---|---|---|
|I01|多层标量残差步长|[实现](I01/algorithm.py)|[配置](I01/config.json)|[测试](I01/test.py)|[结果](I01/record.json)|SCREEN_STOP|
|I02|可学习因子噪声适配|[实现](I02/algorithm.py)|[配置](I02/config.json)|[测试](I02/test.py)|[结果](I02/record.json)|SCREEN_STOP|
|I03|跨层共享非线性通道|[实现](I03/algorithm.py)|[配置](I03/config.json)|[测试](I03/test.py)|[结果](I03/record.json)|NOT_SELECTED|
|I04|自值与均值校正注意力|[实现](I04/algorithm.py)|[配置](I04/config.json)|[测试](I04/test.py)|[结果](I04/record.json)|SCREEN_STOP|
|I05|块后统计量回投|[实现](I05/algorithm.py)|[配置](I05/config.json)|[测试](I05/test.py)|[结果](I05/record.json)|SCREEN_STOP|
|I06|零和 QKV 低秩更新|[实现](I06/algorithm.py)|[配置](I06/config.json)|[测试](I06/test.py)|[结果](I06/record.json)|DEV_STOP|
|I07|同语法位置内的序列去拥挤|[实现](I07/algorithm.py)|[配置](I07/config.json)|[测试](I07/test.py)|[结果](I07/record.json)|DEV_STOP|
|I08|输出配分稳定项反传至主干|[实现](I08/algorithm.py)|[配置](I08/config.json)|[测试](I08/test.py)|[结果](I08/record.json)|SCREEN_STOP|
|I09|前后段损失差正则|[实现](I09/algorithm.py)|[配置](I09/config.json)|[测试](I09/test.py)|[结果](I09/record.json)|SCREEN_STOP|
|I10|跨头最近回指重建|[实现](I10/algorithm.py)|[配置](I10/config.json)|[测试](I10/test.py)|[结果](I10/record.json)|SCREEN_STOP|
|I11|浅层生成深层线性算子|[实现](I11/algorithm.py)|[配置](I11/config.json)|[测试](I11/test.py)|[结果](I11/record.json)|DIAGNOSTIC_ONLY|
|I12|跨深度动态限幅|[实现](I12/algorithm.py)|[配置](I12/config.json)|[测试](I12/test.py)|[结果](I12/record.json)|SCREEN_STOP|
|I13|多层注意力有符号对比变换|[实现](I13/algorithm.py)|[配置](I13/config.json)|[测试](I13/test.py)|[结果](I13/record.json)|SCREEN_STOP|
|I14|跨塔分歧驱动深浅融合|[实现](I14/algorithm.py)|[配置](I14/config.json)|[测试](I14/test.py)|[结果](I14/record.json)|SCREEN_STOP|
|I15|最大加法深度路径|[实现](I15/algorithm.py)|[配置](I15/config.json)|[测试](I15/test.py)|[结果](I15/record.json)|SCREEN_STOP|
|I16|连续三平移的定向体积|[实现](I16/algorithm.py)|[配置](I16/config.json)|[测试](I16/test.py)|[结果](I16/record.json)|SCREEN_STOP|
|I17|前缀分量起始事件|[实现](I17/algorithm.py)|[配置](I17/config.json)|[测试](I17/test.py)|[结果](I17/record.json)|SCREEN_STOP|
|I18|最长重复后缀记忆|[实现](I18/algorithm.py)|[配置](I18/config.json)|[测试](I18/test.py)|[结果](I18/record.json)|SCREEN_STOP|
|I19|声明元素丰富度|[实现](I19/algorithm.py)|[配置](I19/config.json)|[测试](I19/test.py)|[结果](I19/record.json)|DIAGNOSTIC_ONLY|
|I20|分轴符号翻转过程|[实现](I20/algorithm.py)|[配置](I20/config.json)|[测试](I20/test.py)|[结果](I20/record.json)|SCREEN_STOP|
