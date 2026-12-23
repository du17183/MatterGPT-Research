# 创新点 2　六轮 300 项持续筛查进度

**当前未定题。** 把参考技术方向转为六轮，每轮各筛查 50 机制。状态表区分档案排除、实验证据不足、候选原型和验证。三维质量、真实冷启动和同预算双对照使用同一冻结评估。以下均为本次新增工作。

| 轮 | 主线 | 实际证据与判断 |
| ---: | --- | --- |
| 1 | [周期图联合编辑](../../innovation2-cross-wave1/reports/Search_50.md) | CPU 开发 161 → 170；4090 新开发复验相对同六候选吞吐 +6.06%；六组正式只有 3/6 过线。 [正式验收](../../innovation2-cross-wave1/reports/Formal_Decision.md) |
| 2 | [精确草稿解码](../../innovation2-cross-wave2/reports/Search_50.md) | 528 条真实轨迹离线回放，复制上一边的最佳 Q07 开发轮次减少 45.22%。正式历史 B 组约需 67% 的解码区间进入墙钟节省。 [专项证据](../../innovation2-cross-wave2/reports/Draft_Evidence.md) |
| 3 | [低秩图更新与几何归因](../../innovation2-cross-wave3/reports/Search_50.md) | 完整重算与闭式更新一致。编辑后谱变化与三维新增的距离范围明显重叠。实际最终重复对多在松弛后可见。 [专项证据](../../innovation2-cross-wave3/reports/Geometry_Evidence.md) |
| 4 | [输入声明置换](../../innovation2-cross-wave4/reports/Search_50.md) | CPU 置换合同和 144 条冻结前向回放，4090 的 24 个新组成等预算交付 56 → 58；吞吐 +8.59%，数量 +3.57%，未达双开发线。 [专项证据](../../innovation2-cross-wave4/reports/Orbit_Evidence.md) |
| 5 | [等权重冷加载](../../innovation2-cross-wave5/reports/Search_50.md) | 4090 模型就绪提前约 0.58 s。三组首个 B3 入队基本持平，完整吞吐变化 −0.77%、−0.69%、+12.02%。 [专项证据](../../innovation2-cross-wave5/reports/Cold_Start_Evidence.md) |
| 6 | [冻结验证依赖切片](Search_50.md) | CPU 两次各 720 条原生判断一致。联合模型快速装载后，三组完整吞吐 +2.78%、−0.10%、+9.28%，合并 +3.72%。 [专项证据](Native_Slicing_Evidence.md) |

第一轮的正式验证是本轮最接近定题的候选。在从冷启动到最终 D4 的同预算比较中，130 份合理唯一 CIF 对应同六候选基线 128 份，吞吐仅 +0.13%。稳定的 10% 正式门槛无法以合并数据代替。第四轮发现同一组成的原子声明方式确实会影响独立生成，但目前只能作为后续筛查候选。第五、六轮定位了模型装载、原生校验准备和 B3 关键路径间的关系，已复现实测等价性。

本次使用真实 RTX 4090 做开发与正式推理，其中正式组的 48 个组成和六种 Seed 事前封存。C2、B3、E3、D4、原 checkpoint 与论文 R2 保持冻结，未训练，R3 暂缓。每轮报告所链接的代码、数据和 SHA256 清单均可本地复核。
