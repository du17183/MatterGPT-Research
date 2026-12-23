# 本轮资源身份

附件第 7、8 节授权在不抢占正式项目的前提下执行训练，GPU 总上限 32 GPU·h。默认命令命名空间看不到设备文件。宿主只读核验可读取实际 GPU 状况，表明 compute-1 的 8 张卡和已有连接的 compute-3 的 8 张卡均满载，两机未启动本项目 CUDA。compute-2 首次 SSH 遇连接 reset，后续重连可达。其他七卡均有计算。GPU0 UUID、进程、启动与释放内核状态附在 logs/gpu_prelaunch.txt 与 logs/gpu_release.txt。只有 2045021、2514654 两个 20 天左右的常驻 Python 进程，各占 322 MiB，四次 pmon 未显示实际 SM 或显存计算。按当前协议的优先空闲与不抢占要求，执行单卡非抢占轻装载，并设 guard 遇新增进程或旧进程开始计算即停止。

持卡秒数以写入本轮 gpu_lease.json 后到 GPU 程序完全退出、确认释放为准。CPU 数据准备和闭环评价均另计，未清理任何进程、设备、共享缓存或环境。执行期间 guard 清单来自 gpu_lease.guard.jsonl。
