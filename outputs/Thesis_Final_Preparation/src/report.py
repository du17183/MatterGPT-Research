from docx import Document
from docx.shared import Pt,Mm,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement as O
from docx.oxml.ns import qn
D=Document();s=D.sections[0];s.page_height=Mm(297);s.page_width=Mm(210);s.left_margin=s.right_margin=Mm(21);s.top_margin=Mm(23);s.bottom_margin=Mm(22);s.header_distance=Mm(11);s.footer_distance=Mm(11)
ink='18354D';jade='006B63';rust='923D20';gray='476173'
def font(r,size=11,color=ink,b=False):
 r.font.size=Pt(size);r.font.name='Noto Sans CJK SC';r._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Noto Sans CJK SC');r.bold=b;r.font.color.rgb=RGBColor.from_string(color);return r
for n in ('Normal','Heading 1','Heading 2','Title'):
 f=D.styles[n];font(f,11);f.paragraph_format.space_after=Pt(6);f.paragraph_format.line_spacing=Pt(19)
h=s.header.paragraphs[0];font(h.add_run('材料逆向生成研究　　　计算机专业硕士论文定题汇报'),9,gray)
h=s.footer.paragraphs[0];font(h.add_run('方法与实验证据　　2026 年 12 月 18 日'),9,gray)
tab=O('w:ptab')
for k,v in [('alignment','right'),('relativeTo','margin'),('leader','none')]:tab.set(qn('w:'+k),v)
h.add_run()._r.append(tab);v=O('w:fldSimple');v.set(qn('w:instr'),'PAGE');h._p.append(v)
def txt(t,kind=0):
 a=D.add_paragraph(style=['Normal','Heading 1','Heading 2','Normal','Normal'][kind]);z=a.paragraph_format
 z.space_before=Pt([2,0,9,7,9][kind]);z.space_after=Pt([6,12,5,7,6][kind]);z.line_spacing=Pt([19,34,23,20,15][kind]);z.keep_with_next=kind in [1,2]
 font(a.add_run(t),[11,21,14,11.5,9][kind],[ink,ink,jade,rust,gray][kind],kind in [1,2,3])
def page(title,intro):
 if D.paragraphs:D.add_page_break()
 txt(title,1);txt(intro,3)
def table(widths,lines):
 tb=D.add_table(rows=0,cols=len(widths));tb.autofit=False
 for c,w in zip(tb.columns,widths):c.width=Mm(w)
 for i,vals in enumerate(lines):
  cells=tb.add_row().cells
  for j,(c,v,w) in enumerate(zip(cells,vals,widths)):
   c.width=Mm(w);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER;pr=c._tc.get_or_add_tcPr();sh=O('w:shd');sh.set(qn('w:fill'),ink if i==0 else 'E9F3F3' if i%2 else 'F5F8FA');pr.append(sh)
   p=c.paragraphs[0];p.paragraph_format.space_before=Pt(5);p.paragraph_format.space_after=Pt(5);p.paragraph_format.line_spacing=Pt(16)
   font(p.add_run(v),10,'FFFFFF' if not i else jade if not j else ink,not i or not j)
page('材料逆向生成研究','请导师评估能否将受约束深度学习生成与保序数值重构列为两个方法章节。第一项已有外部目标验证。第二项建议按应用改进型算法评议。')
txt('从离散生成到连续求解',2)
txt('条件生成模型输出晶体的字符串表示。只有端点引用和周期边合法，结构才有机会通过三维重构。同一张周期图在不同的浮点执行顺序下也可能得到不同的三维终点。这两个问题分别影响候选产出和实验可比性。')
table([31,71,66],[['阶段','具体方法','主要证据'],['生成 C2','动态端点引用和闭合预算约束，在线更新合法词集合。','128 个外部目标，合理率提高 20.67 个百分点。'],['重构 B3','跨扰动点批量计算几何量，保持点内参考运算顺序。','固定求解点的局部降时为 28.07%，保留参考数值路径。'],['系统验证','三维匹配、质量约束选择和跨阶段执行优化。','分别评价结构多样性、质量和冷启动交付吞吐。']])
txt('两项贡献如何分开验证',2)
txt('生成实验固定 Transformer 权重、提示、采样带和重构标准，只改变可选动作。重构实验固定生成结果、差分步长和求解器，在相同数值预算内比较不同求值实现。系统实验另测生成到交付的总成本。')
txt('当前进度',2)
txt('原论文已在新机重新编译为 81 页。新机配对复现覆盖三份权重和 576 条真实生成。第二项方法已有独立九页草稿，保留所有未达标结果。完整改稿等待定题意见。')
txt('建议讨论的核心问题是，局部计算收益和参考路径复现能否共同支持第二项贡献。',3)
txt('依据为 P116 外部目标实验、W46 独立确认、W47 消融及 12 个新组成的同核对照。',4)
page('第一项方法　动态约束解码','在 3,072 对提议中，C2 多得到 635 份合理晶体结构。按目标配对的差值为 20.67 个百分点，95% 置信区间为 16.93 至 24.61 个百分点。')
txt('从允许写数字到允许引用某个节点',2)
txt('普通字段语法只能要求端点位置填写数字。C2 根据已经声明的原子数限制编号，读完平移词后才更新覆盖。每条边需要三个词，最多新增两个端点。若尚缺五个节点，后续至少需要九个词。只有完整边结束且全部节点已覆盖，才允许自然结束。')
txt('同一提示和随机带下的未筛输出',2)
table([43,39,39,47],[['冻结训练种子','原生成 C0','约束生成 C2','合理率差（百分点）'],['9301','654 / 1,024','896 / 1,024','23.63'],['9302','763 / 1,024','929 / 1,024','16.21'],['9303','713 / 1,024','940 / 1,024','22.17'],['合计','69.34%','90.01%','20.67']])
txt('128 个外部目标各有三份权重，每份权重生成八条。按目标区组重抽两万次。两个子集各 64 个目标，历史组成的新条件与审计范围内未见组成分别提高 24.48 和 16.86 个百分点。',4)
txt('贡献和限制',2)
txt('增量解析与语法约束已有先例。本文针对周期边声明、引用和剩余窗口给出相位化的许可条件。早期只限制提前结束时提高 14.3 个百分点，但现有消融不能分离端点与预算的全部独立效应。')
txt('外部实验固定组成和晶系，连续属性只输入形成能。带隙由代理事后评价。全覆盖也不保证图连通、能够结束或形成物理稳定材料。')
txt('依据为 P16 配对消融、P116 逐请求记录与 P118 组件审计。相关方法包括 PICARD 和语法约束解码。',4)
page('第二项方法　保序批量有限差分','B3 可以复现指定串行目标的数值路径，并降低局部求值开销。与调用同一保序计算核的 SciPy 接口相比，完整重构没有稳定速度优势。')
txt('现有方法与本项目改动',2)
txt('沿用有界单边差分与 L-BFGS-B。将共享周期拓扑的扰动行批量组织，逐点保留参考 FP64 表达式和加法顺序，按全局坐标回填。SciPy 可以有序返回结果，但返回顺序本身不能约束目标内部求和。预算预约、内存分块与对象复用属于保障措施。')
table([57,36,35,40],[['84 个组成，原生协议','轨迹一致','字节一致','三维匹配'],['保序批量 B3','84','84','84'],['普通 NumPy 向量化','50','52','82'],['只改变归约次序','0','7','81']])
txt('W47 复用 W46 的组成。反序归约的 81 对仍通过结构匹配，不能将路径不同直接解释为无效。',4)
txt('控制对照后还剩多少收益',2)
table([64,29,29,46],[['比较对象','原生降时','严格降时','测量范围'],['串行参考，58 组成','7.05%','5.14%','完整重构'],['SciPy 多进程，84 组成','6.16%','4.44%','完整重构'],['单独批量化几何，84 组成','25.16%','25.21%','求解阶段'],['同核回调，新增 12 组成','−0.19%','1.12%','完整重构']])
txt('严格预算未达 5% 确认线。只改变几何批量机制时，完整降时为 1.57% 和 1.79%，区间均跨零。目标构建和松弛仍占用大量时间。')
txt('专项 144 次记录的轨迹摘要和停止字段一致，72 对 CIF 字节及三维匹配一致。定点复放的 16,884 个扰动目标和 430 个梯度均逐位一致。适用范围限指定软件栈。',4)
page('系统证据与待确认事项','建议保留两章算法研究和一章系统验证。系统通过自己的验收，不能由此推断单个数值算法也通过了相同门槛。')
txt('系统研究的独立证据',2)
txt('P116 使用同一候选池八选三。D4 使平均指纹距离从 0.09677 增至 0.14767，合理唯一数从 1,072 增至 1,129。联合代理命中率从 92.45% 变为 92.27%。精确最大和选择可以取得更高均距。')
txt('I11 在两轮各六组中均超过固定版 10% 的吞吐门槛。合并提升为 26.55%，相对同预算原六候选为 16.77%。换用更强系统对照后，增量为 3.14% 和 2.60%。早期固定资源重放曾由 70.50 降至 52.92 份每分钟，两组协议分别保留。')
txt('仍需正面说明的差异',2)
txt('12 个原目标在新机上生成的 576 条序列全部一致。原生成仍为 147 份合理 CIF，C2 由 246 变为 244。391 对双方均合理的终点中，298 对双向匹配。两条新增判退的晶格条件数都超过 30，底层差异来源未唯一确定。')
txt('独立势能复评中，12 对只有 6 对双收敛，D4 终态能量平均高 0.0933 eV/atom。正式第一性原理配对未完成，不主张物理稳定性提高。')
txt('请导师确认',2)
txt('一、论文题目是否采用《材料逆向生成研究》，第三章是否以固定组成的受约束生成作为第一项方法？')
txt('二、是否接受以局部效率和同环境参考一致性为证据的 B3 应用改进型算法？若需额外证据，请明确要求的对照与指标。')
txt('三、是否同意将三维去重、多样性选择和执行优化列为系统成果，并按现有证据限定物理结论？')
txt('依据为 P116、P117、P410、Batch16、I11 正式计时、W48、W49-A 和本轮逐请求复现表。',4)
D.core_properties.title='材料逆向生成研究';D.core_properties.subject='双创新点定题与证据评估';D.core_properties.author='研究汇报'
D.save('Thesis_09_Supervisor_Report.docx')
