# I01 运行实现

| 部分 | 落点 | 身份和边界 |
| --- | --- | --- |
| 原数据连接与注册 | [data122.py](src/data122.py) | 只读历史，以 P10 精确等价和 P121 整数图搬运复用；失败保留。 |
| 图编码与预测 | [model122.py](src/model122.py) | 五臂接口一致，原模型源码不修改。 |
| CPU 接口检测 | [test122.py](src/test122.py) | 锁定数据量、图方向、参数配平、正定及有限差分、置换/原点、关边和零残差。 |
| 固定训练配置 | [train122.py](src/train122.py)，[config](data/train_001/config.json) | 420 步各 24 输入，唯一 seed 12201，校准选档后在真实测试折推理。 |
| 几何与端点分析 | [evaluate122.py](src/evaluate122.py) | 统一 CIF 往返、geometry guard、双向 StructureMatcher、EconNN 与 E2。P6/完整 Stage 3 按已存身份验证。 |
| 视图持出 | [views122.py](src/views122.py) | 新的节点排列、原点、晶胞基压力测试，不修改训练。 |

复现依次运行 data122、test122、train122、evaluate122、views122，调用既有项目 Python 环境，CUDA_VISIBLE_DEVICES 置空、OMP_NUM_THREADS/OPENBLAS_NUM_THREADS/MKL_NUM_THREADS=1、PYTHONDONTWRITEBYTECODE=1。数据和训练产物使用排他写入，复跑需事先复制到新运行目录。测试输出全保留，SHA 见本目录清单。
