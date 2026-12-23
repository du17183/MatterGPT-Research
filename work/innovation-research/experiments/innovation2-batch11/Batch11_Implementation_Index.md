# 实现索引

[主干和增量路径](src/backbone.py) · [同预算拟合](src/fit.py) · [实际生成](src/screen.py) · [配对核验](src/verify.py)

初筛失败标 SCREEN_STOP，过初筛但未赢得方向名额为 NOT_SELECTED，诊断组不可事后晋级。

|ID|名称|实现|配置|测试|记录|结果|
|---|---|---|---|---|---|---|
|I01|六路固定掩码的瓶颈网络|[实现](I01/algorithm.py)|[配置](I01/config.json)|[测试](I01/test.py)|[结果](I01/record.json)|SCREEN_STOP|
|I02|批内秩一权值集成|[实现](I02/algorithm.py)|[配置](I02/config.json)|[测试](I02/test.py)|[结果](I02/record.json)|SCREEN_STOP|
|I03|反向配对的隐变量|[实现](I03/algorithm.py)|[配置](I03/config.json)|[测试](I03/test.py)|[结果](I03/record.json)|SCREEN_STOP|
|I04|软路由与生成分支绑定|[实现](I04/algorithm.py)|[配置](I04/config.json)|[测试](I04/test.py)|[结果](I04/record.json)|DEV_STOP|
|I05|按成员重接注意力头|[实现](I05/algorithm.py)|[配置](I05/config.json)|[测试](I05/test.py)|[结果](I05/record.json)|SCREEN_STOP|
|I06|瓶颈高斯扰动与尺度先验|[实现](I06/algorithm.py)|[配置](I06/config.json)|[测试](I06/test.py)|[结果](I06/record.json)|SCREEN_STOP|
|I07|通路间距保持目标|[实现](I07/algorithm.py)|[配置](I07/config.json)|[测试](I07/test.py)|[结果](I07/record.json)|SCREEN_STOP|
|I08|深层恢复早期分支身份|[实现](I08/algorithm.py)|[配置](I08/config.json)|[测试](I08/test.py)|[结果](I08/record.json)|NOT_SELECTED|
|I09|分支更新体积正则|[实现](I09/algorithm.py)|[配置](I09/config.json)|[测试](I09/test.py)|[结果](I09/record.json)|SCREEN_STOP|
|I10|反事实平均表示约束|[实现](I10/algorithm.py)|[配置](I10/config.json)|[测试](I10/test.py)|[结果](I10/record.json)|DEV_STOP|
|I11|按候选分派不同层直连|[实现](I11/algorithm.py)|[配置](I11/config.json)|[测试](I11/test.py)|[结果](I11/record.json)|SCREEN_STOP|
|I12|非线性路径曲率残差|[实现](I12/algorithm.py)|[配置](I12/config.json)|[测试](I12/test.py)|[结果](I12/record.json)|SCREEN_STOP|
|I13|分支限定的跨塔读写|[实现](I13/algorithm.py)|[配置](I13/config.json)|[测试](I13/test.py)|[结果](I13/record.json)|DIAGNOSTIC_ONLY|
|I14|深度正弦基分工|[实现](I14/algorithm.py)|[配置](I14/config.json)|[测试](I14/test.py)|[结果](I14/record.json)|SCREEN_STOP|
|I15|方向相似度分位读取|[实现](I15/algorithm.py)|[配置](I15/config.json)|[测试](I15/test.py)|[结果](I15/record.json)|SCREEN_STOP|
|I16|边相位轮转状态|[实现](I16/algorithm.py)|[配置](I16/config.json)|[测试](I16/test.py)|[结果](I16/record.json)|SCREEN_STOP|
|I17|有向平移轴各路专属观测|[实现](I17/algorithm.py)|[配置](I17/config.json)|[测试](I17/test.py)|[结果](I17/record.json)|SCREEN_STOP|
|I18|多时间跨度的角色回读|[实现](I18/algorithm.py)|[配置](I18/config.json)|[测试](I18/test.py)|[结果](I18/record.json)|DIAGNOSTIC_ONLY|
|I19|按分支绑定原子锚点|[实现](I19/algorithm.py)|[配置](I19/config.json)|[测试](I19/test.py)|[结果](I19/record.json)|SCREEN_STOP|
|I20|六个坐标系下的前缀表示|[实现](I20/algorithm.py)|[配置](I20/config.json)|[测试](I20/test.py)|[结果](I20/record.json)|SCREEN_STOP|
