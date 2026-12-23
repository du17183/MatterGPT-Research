# 数据的取得与权限

[本次物理文件索引](../data/DATASET_MANIFEST.csv) · [历史数据来源](../slices-inverse-generation/manifests/DATA_INDEX.csv) · [受限资产](../slices-inverse-generation/manifests/RESTRICTED_ASSETS_INDEX.csv) · [离线字段](../results/Offline_Fields.csv)

MP-20、Alexandria、JARVIS、D20000 的训练文件、实测 CIF 和大量重构记录仅在本地快照按原路径保留。P26 数据重建、Q09 身份与重新编码审计和 Batch12–13 过滤各有不同纳入条件。保留来源 ID、拆分、目标、版本和图等价关系。重新编码序列不可当作当年优化器确实看到的原始 token。作者 Alex-20 完整发行包的认证仍缺证据。

带 LOCAL_SHA256_ 的字段代表本地保存的结构内容。还原时在新工作区从备份提取整个对应文件，运行历史校验时使用原始散列。只用当前摘要不能训练或还原全部候选。Git 内的 P115 重放表和 R5 统计切片不包含完整训练集。图例为项目生成的 ScGePt 案例。

若使用旧的个人授权仓库，先独立确认权限和许可。原命令可下载早期恢复包，并不包含后续全部实验。

~~~bash
gh release download recovery-20261210 --repo du17183/slices-inverse-generation-recovery --dir private-assets
~~~

[Q09](../work/innovation-research/experiments/innovation2-q09) · [Batch12](../work/innovation-research/experiments/innovation2-batch12) · [Batch13](../work/innovation-research/experiments/innovation2-batch13)
