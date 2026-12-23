# 实现索引

 
**[数据更正](Correction.md)**　原 I17 和 I18 的特征实现有误。两项重测均未过筛，原 I18 冷启动仅保留资源记录，排除出有效比较。三项正式开发候选名单和判定不变。另见[训练条件覆盖](Training_Support.md)。
[主干和增量路径](src/backbone.py) · [同预算拟合](src/fit.py) · [实际生成](src/screen.py) · [配对核验](src/verify.py)

初筛失败标 SCREEN_STOP，过初筛但未赢得方向名额为 NOT_SELECTED，诊断组不可事后晋级。

|ID|名称|实现|配置|测试|记录|结果|
|---|---|---|---|---|---|---|
|I01|查询方向与模长分解|[实现](I01/algorithm.py)|[配置](I01/config.json)|[测试](I01/test.py)|[结果](I01/record.json)|SCREEN_STOP|
|I02|Hadamard 因子值写入|[实现](I02/algorithm.py)|[配置](I02/config.json)|[测试](I02/test.py)|[结果](I02/record.json)|SCREEN_STOP|
|I03|反射链键适配|[实现](I03/algorithm.py)|[配置](I03/config.json)|[测试](I03/test.py)|[结果](I03/record.json)|DEV_STOP|
|I04|动态分段前馈激活|[实现](I04/algorithm.py)|[配置](I04/config.json)|[测试](I04/test.py)|[结果](I04/record.json)|SCREEN_STOP|
|I05|同位置跨头响应归一化|[实现](I05/algorithm.py)|[配置](I05/config.json)|[测试](I05/test.py)|[结果](I05/record.json)|SCREEN_STOP|
|I06|双头联合地址通路|[实现](I06/algorithm.py)|[配置](I06/config.json)|[测试](I06/test.py)|[结果](I06/record.json)|SCREEN_STOP|
|I07|端点回归等待监督|[实现](I07/algorithm.py)|[配置](I07/config.json)|[测试](I07/test.py)|[结果](I07/record.json)|SCREEN_STOP|
|I08|新平移到达监督|[实现](I08/algorithm.py)|[配置](I08/config.json)|[测试](I08/test.py)|[结果](I08/record.json)|SCREEN_STOP|
|I09|边进度估计|[实现](I09/algorithm.py)|[配置](I09/config.json)|[测试](I09/test.py)|[结果](I09/record.json)|NOT_SELECTED|
|I10|同源边关系重建|[实现](I10/algorithm.py)|[配置](I10/config.json)|[测试](I10/test.py)|[结果](I10/record.json)|DEV_STOP|
|I11|多深度级联瓶颈|[实现](I11/algorithm.py)|[配置](I11/config.json)|[测试](I11/test.py)|[结果](I11/record.json)|DEV_STOP|
|I12|远距离可控直通|[实现](I12/algorithm.py)|[配置](I12/config.json)|[测试](I12/test.py)|[结果](I12/record.json)|SCREEN_STOP|
|I13|跨层扩张时间卷积|[实现](I13/algorithm.py)|[配置](I13/config.json)|[测试](I13/test.py)|[结果](I13/record.json)|SCREEN_STOP|
|I14|跨层增量幂均值|[实现](I14/algorithm.py)|[配置](I14/config.json)|[测试](I14/test.py)|[结果](I14/record.json)|SCREEN_STOP|
|I15|跨层最小二乘重建残差|[实现](I15/algorithm.py)|[配置](I15/config.json)|[测试](I15/test.py)|[结果](I15/record.json)|SCREEN_STOP|
|I16|端点有向平移通量|[实现](I16/algorithm.py)|[配置](I16/config.json)|[测试](I16/test.py)|[结果](I16/record.json)|SCREEN_STOP|
|I17|未触及节点计数|[实现](I17/algorithm.py)|[配置](I17/config.json)|[测试](I17/test.py)|[结果](I17/record.json)|SCREEN_STOP|
|I18|元素同类连接密度|[实现](I18/algorithm.py)|[配置](I18/config.json)|[测试](I18/test.py)|[结果](I18/record.json)|DIAGNOSTIC_ONLY|
|I19|重复行连续游程状态|[实现](I19/algorithm.py)|[配置](I19/config.json)|[测试](I19/test.py)|[结果](I19/record.json)|SCREEN_STOP|
|I20|序列化端点顺序统计|[实现](I20/algorithm.py)|[配置](I20/config.json)|[测试](I20/test.py)|[结果](I20/record.json)|SCREEN_STOP|
