# 数据来源与隔离

D_train、D_dev、D_cal 和 D_branch_pool 来自冻结恢复库的认证项目数据。按约分组成、参考结构等价组与商图族做排重。同一组成的全部迭代保持在同一份数据。训练、架构开发、校准与分支富集用途明确，后三者未访问任何新的正式外部标签。上一轮 32 个组成、历次 P116/P406/P410 的正式身份和既有开发队列被排除。P146 Final 保持封存。

外部结构来自 Materials Cloud PBE-v1 和 Materials Project OPTIMADE 的附加页，公开原始响应、查询版本、页范围、原始哈希和准入记录均保留。外部的匿名 StructureMatcher 覆盖可取得项目结构，匿名商图族另行从严筛查。作者完整 Alex-20 发行包仍没有可认证副本，可取得的带隙数据仅能按组成筛查。 [MC3D](https://pubs.rsc.org/en/content/articlehtml/2026/dd/d5dd00415b) · [Materials Project OPTIMADE](https://www.optimade.org/providers-dashboard/providers/mp.html)

N13 所用的一个旧组成是已知不匹配诊断，逻辑分离于训练、校准和本轮外部终点评价。八请求系统复核重复旧开发提示和随机带，将新求解后端的系统影响和生成方差分开。

[控制器分组清单](../Learning_Controller_Dataset_Manifest.csv) · [外部准入](external/External_Geometry_Admissions.csv) · [确认执行锁](../confirmation/execution_lock.json)
