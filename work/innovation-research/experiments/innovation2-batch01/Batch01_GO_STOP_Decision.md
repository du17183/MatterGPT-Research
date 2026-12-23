# Batch01 研究判断

开发放行 []。 质量方法同时比较冻结与 MLE，效率方法使用相同序列与缓存。原因 paired no-decline 表示该组成块的同一随机带交付已下降，补齐其他块无法满足预注册逐配对要求。

|ID|判定|原因|开发块数|已交付|份/分|
|---|---|---|---|---|---|
|I01|STOP|dev-b seed[0] 19 < 21 (paired no-decline)|2|39|92.106|
|I02|STOP|dev-b seed[0] 19 < 21 (paired no-decline)|2|39|96.83|
|I03|STOP|dev-b seed[0] 19 < 21 (paired no-decline)|2|38|97.285|
|I04|STOP|dev-b seed[0] 19 < 21 (paired no-decline)|2|39|97.199|
|I05|STOP|quantity、quality 未通过|4|79|98.474|
|I06|STOP|dev-b seed[0] 19 < 21 (paired no-decline)|2|38|94.605|
|I07|STOP|dev-b seed[0] 18 < 21 (paired no-decline)|2|37|95.055|
|I08|STOP|dev-b seed[0] 18 < 21 (paired no-decline)|2|38|93.835|
|I09|STOP|dev-b seed[0] 19 < 21 (paired no-decline)|2|39|96.514|
|I10|STOP|dev-b seed[0] 18 < 21 (paired no-decline)|2|37|93.239|
|I11|STOP|rate 未通过|4|78|97.485|
|I12|STOP|rate 未通过|4|78|99.013|
|I13|STOP|dev-b seed[0] 19 < 21 (paired no-decline)|2|39|97.593|
|I14|STOP|dev-b seed[0] 20 < 21 (paired no-decline)|2|41|103.523|
|I15|STOP|校准门未过|0|—|—|
|I16|STOP|校准门未过|0|—|—|
|I17|STOP|校准门未过|0|—|—|
|I18|STOP|dev-b seed[0] 19 < 21 (paired no-decline)|2|38|95.556|
|I19|STOP|dev-b seed[0] 19 < 21 (paired no-decline)|2|39|98.151|
|I20|STOP|dev-a seed[0] 18 < 19 (paired no-decline)|1|18|90.433|

[预注册](config/protocol.json)　[结果表](Batch01_Experiment_Results.csv)　[逐组成](raw/per_target.csv)

原正式加速门保持固定共享快版逐组严格超过 10%。本批没有用验证误差、结构多样性或单块表现替代正式验收。

## 同一完整开发面板

|方法|合理|唯一|联合|形成能|带隙|秒|份/分|对六 %|对固定 %|
|---|---|---|---|---|---|---|---|---|---|
|fixed|88|70|42|74|61|45.404|92.503|-6.34|0.0|
|six|94|78|46|80|64|47.383|98.769|0.0|6.77|
|mle|95|77|49|78|68|47.924|96.404|-2.39|4.22|
|I05|94|79|47|77|64|48.135|98.474|-0.3|6.45|
|I11|94|78|46|80|64|48.007|97.485|-1.3|5.39|
|I12|94|78|46|80|64|47.267|99.013|0.25|7.04|

逐批计时见 [时间线](raw/timing.csv)。最后一次几何重构结束至交付的中位间隔为 1.836 秒。此间隔含代理、排队与选择，不能作为严格可消除开销。性能因果尚需独立干预验证。

所有结果只支持相应短程设置。预测器、训练臂的辅助分数单独保存。显存是同进程串行峰值，库及图缓存会影响顺序，不能据此比较净模型内存。未使用独立确认或正式名单调参。
