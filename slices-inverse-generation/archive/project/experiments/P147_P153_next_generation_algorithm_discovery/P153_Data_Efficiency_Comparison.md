# 数据效率

| 总标签 | 新增标签 | 开发集选择的对照 | 留出误差下降% | 95% CI % |
| --- | --- | --- | --- | --- |
| 96 | 32 | uncertainty | 8.60 | [5.01,12.64] |
| 128 | 64 | diversity_uncertainty | -2.60 | [-5.60,0.11] |
| 192 | 128 | uncertainty | 0.24 | [-1.98,2.35] |
| 320 | 256 | uncertainty | -0.06 | [-2.08,1.80] |


在极低标签预算 96 时观察到 +8.60% 归一化同组成预测误差下降；128/192/320 档没有一致增益。已标锚点不计新增开销且各臂共享。此处是回顾性 CPU 标签获取，未验证自由生成和真实标注成本，因此不具备第二创新点正式资格。

认证 A 池全为双标，15,646 条合法 0 带隙。P81 台账原始两列非缺失 24,668 条。P76R 的能量单标为评价定位且计算协议不同。

MP 官方可查 API、需要权限与具体 task 追溯。Alexandria 官方入口和历史 P116 有已存版本的真实双标签，当前只作为独立目标来源。OQMD 官方主页请求未取得当前可审计的哈希绑定同协议样本，未引入。三来源的计算定义没有统一校准。 [MP 官方文档](https://docs.materialsproject.org/downloading-data/using-the-api/getting-started) · [Alexandria](https://alexandria.icams.rub.de/) · [OQMD](https://www.oqmd.org/)。
