# 实现索引

[主干和增量路径](src/backbone.py) · [同预算拟合](src/fit.py) · [实际生成](src/screen.py) · [配对核验](src/verify.py)

初筛失败标 SCREEN_STOP，过初筛但未赢得方向名额为 NOT_SELECTED，诊断组不可事后晋级。

|ID|名称|实现|配置|测试|记录|结果|
|---|---|---|---|---|---|---|
|I01|深度注意力 Depth Attention|[实现](I01/algorithm.py)|[配置](I01/config.json)|[测试](I01/test.py)|[结果](I01/record.json)|SCREEN_STOP|
|I02|守恒双流传输 Conservative Two-Stream|[实现](I02/algorithm.py)|[配置](I02/config.json)|[测试](I02/test.py)|[结果](I02/record.json)|SCREEN_STOP|
|I03|首层值残差 First-Value Skip|[实现](I03/algorithm.py)|[配置](I03/config.json)|[测试](I03/test.py)|[结果](I03/record.json)|SCREEN_STOP|
|I04|跨层键值重读 Shallow KV Retrieval|[实现](I04/algorithm.py)|[配置](I04/config.json)|[测试](I04/test.py)|[结果](I04/record.json)|SCREEN_STOP|
|I05|条件分支交叉缝合 Cross-Stitch|[实现](I05/algorithm.py)|[配置](I05/config.json)|[测试](I05/test.py)|[结果](I05/record.json)|DEV_STOP|
|I06|双向条件调制 Reciprocal FiLM|[实现](I06/algorithm.py)|[配置](I06/config.json)|[测试](I06/test.py)|[结果](I06/record.json)|SCREEN_STOP|
|I07|查询键长度校正 QK-Norm Bridge|[实现](I07/algorithm.py)|[配置](I07/config.json)|[测试](I07/test.py)|[结果](I07/record.json)|SCREEN_STOP|
|I08|并行虚拟前缀 Parallel Prefix Bank|[实现](I08/algorithm.py)|[配置](I08/config.json)|[测试](I08/test.py)|[结果](I08/record.json)|SCREEN_STOP|
|I09|内部激活重标定 IA3 Scaling|[实现](I09/algorithm.py)|[配置](I09/config.json)|[测试](I09/test.py)|[结果](I09/record.json)|DIAGNOSTIC_ONLY|
|I10|前馈组压缩激励 Grouped SE|[实现](I10/algorithm.py)|[配置](I10/config.json)|[测试](I10/test.py)|[结果](I10/record.json)|SCREEN_STOP|
|I11|历史值时移 Temporal Shift|[实现](I11/algorithm.py)|[配置](I11/config.json)|[测试](I11/test.py)|[结果](I11/record.json)|DIAGNOSTIC_ONLY|
|I12|动态边窗卷积 Dynamic Edge Window|[实现](I12/algorithm.py)|[配置](I12/config.json)|[测试](I12/test.py)|[结果](I12/record.json)|SCREEN_STOP|
|I13|正特征核路径 Positive-Kernel Path|[实现](I13/algorithm.py)|[配置](I13/config.json)|[测试](I13/test.py)|[结果](I13/record.json)|SCREEN_STOP|
|I14|多尺度指数记忆 Multi-Pole History|[实现](I14/algorithm.py)|[配置](I14/config.json)|[测试](I14/test.py)|[结果](I14/record.json)|SCREEN_STOP|
|I15|前驱寻址后继取值 Induction Retrieval|[实现](I15/algorithm.py)|[配置](I15/config.json)|[测试](I15/test.py)|[结果](I15/record.json)|SCREEN_STOP|
|I16|周期平移前缀矩 Translation Moments|[实现](I16/algorithm.py)|[配置](I16/config.json)|[测试](I16/test.py)|[结果](I16/record.json)|SCREEN_STOP|
|I17|同端点重访间隔 Endpoint Return Time|[实现](I17/algorithm.py)|[配置](I17/config.json)|[测试](I17/test.py)|[结果](I17/record.json)|SCREEN_STOP|
|I18|前缀关联计数分布 Incidence Profile|[实现](I18/algorithm.py)|[配置](I18/config.json)|[测试](I18/test.py)|[结果](I18/record.json)|SCREEN_STOP|
|I19|闭边三元绑定 Edge Binding|[实现](I19/algorithm.py)|[配置](I19/config.json)|[测试](I19/test.py)|[结果](I19/record.json)|SCREEN_STOP|
|I20|端点定向消息 Incident Message Memory|[实现](I20/algorithm.py)|[配置](I20/config.json)|[测试](I20/test.py)|[结果](I20/record.json)|DIAGNOSTIC_ONLY|
