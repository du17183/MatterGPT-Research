# 08　论文图表与建议引用位置

25 项建议按共享数据与解释合为 19 张矢量图。每张同名 PDF 可直接排版，SVG 保留可选文字。源程序 figure_sources/draw.py，数据在 figure_data。R2 中未找到对应 draw.io 原件，原 6 幅 SVG 及绘图脚本另存 originals。示意图只说明机制，图 14 为固定求解轨迹上同点误差。图 25 按记录 ID 取首个新旧双向匹配的 C2 请求，未按属性排序。结构投影不能证明稳定性。

|图号|中文图题|建议位置|数据和说明|
|---|---|---|---|
|[01](figures/01.svg)|冻结 MatterGPT 的两个条件分支|2.4|model.py 与 config/lock.json|
|[02](figures/02.svg)|从条件提示到晶体交付的两个干预位置|2.2、5.1|P116、P410|
|[03_04](figures/03_04.svg)|声明、覆盖和预算的必要条件示例|3.3、3.4|mask30.py，构造示例，无实验量|
|[05](figures/05.svg)|C2 每一步的状态更新和失败处理|3.5|scheduler_interface.py|
|[06](figures/06.svg)|P96 互斥判定中的未交付请求|3.1|failures.csv，每臂 3,072|
|[07_09](figures/07_09.svg)|合理率的权重及组成分层|3.7、3.9|summary.csv，分组不可相加|
|[08](figures/08.svg)|自由生成组件配对差及 95% 区间|3.8|P16，ablation.csv，不能跨行相加|
|[10_11](figures/10_11.svg)|参考逐点求值与保序批处理|4.3、4.4|P400、P401|
|[12_13](figures/12_13.svg)|周期图的几何依赖及浮点边界|4.4、4.5|B3 独立章，算法与式 4.1 至 4.5|
|[14](figures/14.svg)|JVASP-8063 参考轨迹上的反序归约误差|4.5|fixed_trace.csv，7 个同点比较，非自由轨迹|
|[15](figures/15.svg)|按物理行预约与真实预算反例|4.6|P403，budget.csv|
|[16](figures/16.svg)|完整重构降时及 95% 区间|4.8、4.9|contrasts.csv，W46、W47、专项，图19为原生协议|
|[17](figures/17.svg)|完整重构核秒降幅及 95% 区间|4.8、4.9|contrasts.csv，W46、W47、专项，图19为原生协议|
|[19](figures/19.svg)|局部与全程的降时及 95% 区间|4.8、4.9|contrasts.csv，W46、W47、专项，图19为原生协议|
|[18](figures/18.svg)|W47 相对参考数值路径的分层一致性|4.9|consistency.csv，原生协议，每臂 84|
|[20_21_22](figures/20_21_22.svg)|系统层的三维匹配与多样化交付|5.2 至 5.4|P65、P111|
|[23](figures/23.svg)|I11 的三项执行调整|5.5|i11-factorial 与 W49-A|
|[24](figures/24.svg)|I11 两轮正式验收的逐组吞吐|5.6|system.csv，固定版每组成 3 提议，后两者为 6 提议|
|[25](figures/25.svg)|新机实际 ScGePt 结构的两个笛卡尔投影|5.8|example.json、CIF 及请求标识，分数坐标按单位晶胞取模，边框为晶胞，无虚构键|
