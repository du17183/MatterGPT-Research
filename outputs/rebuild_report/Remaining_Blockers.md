# 未执行范围与历史缺项

| 项目 | 状态 | 说明 |
| --- | --- | --- |
| 冻结主流程运行依赖 | READY | 正式三份 MatterGPT、NequIP S/L、GFN-FF、D4 两份 ALIGNN 与历史 HTS 代理均已核验或实测。 |
| 正式全量复跑与训练 | NOT_RUN | 本次完成 Level A、B、C。Level D、H20 全队列和历史训练按任务边界留档。 |
| 跨机原始精度合同 | PARTIAL | P406 独立请求的新旧机结构匹配。初始坐标和边界、求解轨迹与 CIF 字节存在差异。RTX 4090 三个共同请求的 token 一致，logits 字节有差异。 |
| 作者完整 Alex‑20 原始发行包 | BLOCKED | P445 与私有迁移说明均未找到可认证的完整原发行副本。补档已恢复项目实际使用的训练、验证、参考结构与划分。 |
| 旧环境路径 | READY | 两个旧 venv 的 6 个机器专用解释器链接记录为外部路径。本机已有独立环境。 |
| 可再生成文件 | READY | 补档明确省略 2 个 Git 元数据目录和 3 个 Python 字节码缓存目录。已另检出唯一指定的 SLICES Git 提交。 |
| 原服务器其余文件 | PARTIAL | 对账范围覆盖已发布 Git、公开 Release 和三套私有 Release。未列入迁移包的历史中间训练权重及其他主机文件按原索引留档。 |
| DFT 与学校手续 | NOT_RUN | GFN-FF、NequIP 和 ALIGNN 的验证是原项目范围。论文个人字段、学校格式提交和查重留给作者。 |

补档中已由基础包校验的 24,553 文件属于覆盖项。其余明确省略记录可在本机 `recovery_assets/restored/_BACKUP_METADATA` 中查阅。

[复现范围](Final_Rebuild_Decision.md) · [归档对账](Historical_Experiment_Recovery.csv)
