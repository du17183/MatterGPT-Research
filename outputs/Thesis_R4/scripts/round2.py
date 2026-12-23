from pathlib import Path as P
import re
def patch(n,reps):
 p=P(n);s=p.read_text()
 for x,y in reps:s=s.replace(x,y)
 p.write_text(s)
patch('frontmatter/abstracts.tex',[(r'\\ChineseKeywords'.replace('\\\\','\\'),'\n'+r'\ChineseKeywords')])
for p in ['thesis_revision4.tex','frontmatter/identity.tex']:
 patch(p,[('[待填]',''),('[To be completed]','')])
patch('thesis_revision4.tex',[(r'\EnglishCollege{}','')])
patch('ustbthesis.cls',[(r'\IfFontExistsTF{SimSun}{\def\ustbUseSchoolFonts{yes}}{}',''),(r'\IfFontExistsTF{Times New Roman}{\setmainfont{Times New Roman}}',r'\ifdefined\ustbUseSchoolFonts\setmainfont{Times New Roman}\else'),(r'{lmroman10-regular.otf}}}',r'{lmroman10-regular.otf}}}\fi'),('博士学位论文','硕士学位论文'),('\\pagestyle{empty}\n本人','\\pagestyle{fancy}\n本人')])
p=P('chapters/chapter1.tex');s=p.read_text()
for x,y in [('材料数据库给出了','结构与性质的配对数据使两类计算成为可能。给定已有结构，可用正向模型预测性质并排序。给定目标性质，则要从多个可能的原子排列中生成候选。若两步共用一个模型评分，生成偏差和预测误差便难以分离。'),('数据的来源同样','同一化学式可对应多种晶型。不同数据库的能量参照、松弛条件和去重口径也存在差异。因此，检验模型在新组成上的表现，需要按约分组成划分数据。'),('若研究问题是已知组成','结构预测侧重与已知晶体的匹配，性质导向的候选生成则允许同一条件对应多个晶型。本文关注后者。'),('若一条周期边','一条边可以符合文法却占去最后的可用位置。还有两个节点尚未被引用、只够再写一条边时，两个端点就必须恰好选中这两个节点。仅用字段类型或固定编号表都无法表达这一条件。'),('同一次差分请求','同一基点的扰动可以独立调度，但批量执行若改变求和顺序，差异会经过差商、线搜索和边界判断逐层传递。只比较总时间就无法识别提速来自计算组织还是迭代路径改变。')]:
 s=re.sub('^'+x+'.*$',y,s,flags=re.M)
s=s.replace('其表示和采样接口与本文的离散周期图流水线有实质差异。本文固定 MatterGPT 的权重，因而可以在相同概率模型下单独考察解码策略。','')
p.write_text(s)
p=P('appendix/reproducibility.tex');s=p.read_text().split(r'\section{可用范围}')[0];p.write_text(s+'\n论文排版与实验运行相互独立。复算生成结果还需要相应权重、计算环境及数据使用许可。\n')
patch('chapters/chapter4.tex',[('两种方法、两协议','两种方法、两种协议'),('实验沿用四组输入','保留参考轨迹的比较使用四组输入'),('原生和严格下','原生与严格协议下'),('原生和严格完整','原生和严格协议的完整'),('配对重抽','配对重抽'),('本文减少的是重复调度和几何计算的组织开销，不降低一般稠密问题的渐近工作量。','批量组织节省了调度开销，稠密矩阵运算的渐近工作量保持不变。')])
patch('chapters/chapter5.tex',[('补充实验使用另一势模型','补充实验使用 MatterSim 势模型'),('另 5 组负载','另 5 组负载'),('第 20 个','第 20 个'),('两种原始策略','原始采样和约束采样'),('在这 6 对中，多样化选择的终能均更高，按每原子计算的平均差为','在这 6 对中，多样化选择与质量排序的终态能量之差按每原子计算，平均值为')])
