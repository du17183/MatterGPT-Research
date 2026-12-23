# Batch02 新文献与机制边界

* P4，Weiyang Liu、Zeju Qiu、Yao Feng、Yuliang Xiu、Yuxuan Xue、Longhui Yu、Haiwen Feng、Zhen Liu、Juyeon Heo、Songyou Peng、Yandong Wen、Michael J. Black、Adrian Weller、Bernhard Schölkopf，ICLR 2024，[Parameter-Efficient Orthogonal Finetuning via Butterfly Factorization](https://arxiv.org/html/2311.06243v2)，[项目与会议](https://boft.wyliu.com/)，[代码](https://github.com/wy1iu/butterfly-oft)。方法段用分解的正交变换共享调整预训练权重。I03 采用三个固定间距的成对旋转，使所有输出行的内积在实数下保持不变，未复刻论文训练规模。
* P5，Xiaohu Chai、Tianyu Zhou、Keyang Hu、Jianfeng Tan、Tiwei Bie、Anqi Shen、Dawei Shen、Qi Xing、Shun Song、Tongkai Yang、Le Gao、Feng Yu、Zhengyu He、Dong Du、Yubin Xia、Kang Chen、Yu Chen，OSDI 2025，[Fork in the Road: Reflections and Optimizations for Cold Start Latency in Production Serverless Systems](https://www.usenix.org/conference/osdi25/presentation/chai-xiaohu)，[方法正文](https://www.usenix.org/system/files/osdi25-chai-xiaohu.pdf)，[AFaaS 公开轨迹](https://github.com/antgroup/AFaaS)。方法第 4 节讨论种子分层、运行时调用和资源准备。公开轨迹与可复现实验的运行时代码分开。I11 借鉴祖先状态共享，按本机导入成本估计 D4 是否应从几何进程派生。冷启动到 D4 计入全部初始化时间。

历史差异见 [前批机制和源码散列](history/batch01.json)。统一加载和进程写时复制已用于原共享快版。I11 的增量限于跨异构阶段的状态继承和代价选择。两种可选执行计划即使节约了时间，也仍需隔离提前启动贡献。
