# P438–P442 复现

本地封存用 SHA256SUMS。逐任务运行记录位于 raw/，冷启动和各阶段启动输出位于 logs/，所有失败均有独立证据目录。公共版的 PUBLIC_SHA256SUMS 有对应的发布覆盖说明。

冻结 P406 得到同一路径下的 src/kernel.py、src/objective_budget_validated.py 与 P403 计数器。原 P96、P95、P352 和冻结权重均由同项目路径解析。P441 的历史复用对照依赖 P416–P437 的源归档。GFN-FF 几何图与 NequIP 路径使用项目已安装 CPU 环境。准备过程只校验本地已有资产。

在新的运行副本下用 prepare438.py 锁定 Pilot，identity438.py 审计组成级排除，reproduction/mirror.py 按冻结源码清单建立私有临时 CPU 镜像。随后用 env.sh 调用 src/pool438.py，在 CPU 工作池就绪后用 src/campaign438.py 测试 profile、workspace、parallel、aot。src/micro438.py 对真实收据中的快照执行对应微基准。整个 BLAS4 重建路径有段错误记录，留在失败证据目录，后续完整 P96 执行配置用 BLAS1。

src/deliver438.py all 检查配对与准入，符合准入才封存开发与独立清单。reproduction/check_delivery.py 验证必备文件及哈希。重新执行使用独立目录，保留历史封存证据。
