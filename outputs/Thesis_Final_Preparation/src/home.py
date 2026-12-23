from pathlib import Path as P
import re,shutil,csv,html
s=P('config/task.md').read_text()
files={k:sorted(set(re.findall('Thesis_'+k+r'_[A-Za-z0-9_]+\.\w+',s))) for k in [f'{i:02d}' for i in range(1,11)]}
cats='研究资产与编译环境|C2 约束解码|B3 保序批量有限差分|新机关键复现|系统评价与验收|R2 审计与 R3 规划|证据表与学术风险|图表制作|导师汇报与答辩|定稿准备度'.split('|')
for k in files:
 for f in files[k]:assert P(f).is_file(),f
files['02'].append('Thesis_02_C2_Mathematics.pdf')
files['08'].append('results/figure_proof.png')
for k,v in {'B3_Final_Assessment.md':'03_B3_Final_Assessment.md','Master_Evidence_Table.csv':'07_Master_Evidence_Table.csv','R2_Audit.md':'06_R2_Full_Audit.md','R3_Revision_Plan.md':'06_R3_Revision_Plan.md','New_Machine_Reproduction.md':'04_New_Machine_Reproduction.md','Supervisor_Report.pdf':'09_Supervisor_Report.pdf','Supervisor_Report.docx':'09_Supervisor_Report.docx','Supervisor_Presentation.pptx':'09_Supervisor_Presentation.pptx','Defense_Questions_and_Answers.md':'09_Defense_Questions_and_Answers.md','Final_Decision.md':'10_Final_Decision.md','Reproduction_Commands.md':'04_Reproduction_Commands.md'}.items():
 shutil.copyfile('Thesis_'+v,'Thesis_'+k)
P('Thesis_C2_Final_Assessment.md').write_text(P('Thesis_02_C2_Experiment_Audit.md').read_text()+'\n\n'+P('Thesis_02_C2_Novelty_Assessment.md').read_text()+'\n\n[动态约束算法](Thesis_02_C2_Algorithm.md) · [数学与伪代码](Thesis_02_C2_Mathematics.pdf)\n')
e=list(csv.DictReader(open('Thesis_Master_Evidence_Table.csv',encoding='utf-8-sig')))
titles=['资产与编译','C2 算法','B3 方法','新机复现','系统验证','论文修订','证据与风险','图表目录','导师材料','准备度']
intro='C2 的外部目标收益足以支持第一章方法研究。B3 建议按应用改进型数值算法提交导师评估，重点论证保序和局部求值效率。第二项的正式学术认定仍待确认。'.replace('第一章方法研究','第一项方法研究')
links=[('最终判断','Thesis_Final_Decision.md'),('导师摘要','Thesis_Supervisor_Report.pdf'),('汇报演示','Thesis_Supervisor_Presentation.pptx'),('第四章草稿','Thesis_03_B3_Chapter_Standalone.pdf'),('数据主表','Thesis_Master_Evidence_Table.csv'),('答辩问答','Thesis_Defense_Questions_and_Answers.md'),('复现方法','Thesis_Reproduction_Commands.md')]
tab=[('C2 外部验证','2,130 至 2,765','每臂 3,072 条未筛提议，合理率提升 20.67 个百分点。'),('B3 机制消融','局部降时 28.07%','几何机制的完整降时仅 1.57% 和 1.79%，区间跨零。'),('同核强基线','−0.19% 和 1.12%','新增 12 组成，专用驱动没有已证实的稳定整程优势。'),('新机复现','576 条词元一致','共同合理的 391 对中 298 对三维匹配，字节一致为零。'),('I11 系统','两轮均为 6/6','固定版之外的同预算比较为 +16.77%，强对照增量更小。')]
md='# 《材料逆向生成研究》定稿准备总览\n\n2026 年 12 月 18 日，第一阶段。'+intro+'\n\n'+' · '.join(f'[{t}]({p})' for t,p in links)+'\n\n|结果|主数值|解释边界|\n|---|---|---|\n'+''.join('|'+ '|'.join(x)+'|\n' for x in tab)
def label(p):
 if p.endswith('.tex'):return 'LaTeX 源文件'
 if p.endswith('.pdf') and '_03_' in p:return '独立方法章'
 if p.endswith('.pdf') and '_02_' in p:return '数学定义与伪代码'
 if p.endswith('.docx'):return '导师摘要可编辑版'
 if p.endswith('.pptx'):return '十二页汇报稿'
 if p.endswith('.pdf'):return '四页导师汇报'
 if p.endswith('.png'):return '图表预览'
 if p.endswith('.csv'):return p.split('_',2)[-1].replace('_',' ')
 return P(p).read_text().splitlines()[0].lstrip('# ').split('　')[-1]
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>材料逆向生成研究 · 定稿准备</title>
<style>body{margin:0;background:#f7f8f7;font:16px/1.7 "Noto Sans CJK SC","Microsoft Yahei",sans-serif;color:#17334c}main,header>div{max-width:1080px;margin:auto;padding:35px 6vw}header{background:#18354d;color:white}header h1{font-size:clamp(28px,5vw,46px);margin:14px 0 8px}header p{max-width:790px;font-size:18px;color:#e7eff2}small{color:#bcebdc}nav{display:flex;flex-wrap:wrap;gap:9px 22px;padding-top:12px}a{color:#006b63;text-decoration:underline;text-underline-offset:4px}nav a{color:white}h2{margin:26px 0 14px}table{border-collapse:collapse;width:100%;background:white;font-size:15px}th,td{text-align:left;border-bottom:1px solid #d3dfe3;padding:13px 15px}th{background:#e4f1ef}td:nth-child(2){color:#006b63;font-weight:bold}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(315px,1fr));gap:5px 32px}.grid section{border-top:1px solid #bdcfd3;padding:6px 0 20px}.grid a{display:block;overflow-wrap:anywhere;margin:8px 0;font-size:15px}b{font-size:12px;color:#637687}figure{margin:8px 0;background:white}img{max-width:100%}aside{border-left:4px solid #a34828;padding-left:16px;color:#743a1e;margin:30px 0}@media(max-width:580px){.grid{grid-template-columns:1fr}th,td{padding:10px 5px;font-size:13px}}@media print{header{background:white;color:#17334c}nav,aside{display:none}header p,small{color:#17334c}section{break-inside:avoid}}</style>
<header><div><small>计算机专业硕士论文　　2026 年 12 月 18 日</small><h1>材料逆向生成研究</h1><p>'''+intro+'</p><nav>'+''.join(f'<a href="{p}">{t}</a>' for t,p in links)+'</nav></div></header><main><h2>定题所需的五项证据</h2><table><tr><th>实验</th><th>结果</th><th>适用范围</th></tr>'+''.join('<tr>'+''.join('<td>'+v+'</td>' for v in z)+'</tr>' for z in tab)+'</table><aside>W46 原生确认通过，严格预算降时 4.44%，未达到 5%。两项算法的主张均不包含真实材料稳定性。原稿保留，尚未发布 R3。</aside><div class="grid"><figure><img src="figures/07_09.svg" alt="P116 合理率按权重与目标分层"></figure><figure><img src="figures/16.svg" alt="不同强基线的完整重构降时"></figure></div><h2>十个阶段的文件</h2><div class="grid">'
for (i,fs),cat in zip(files.items(),cats):
 md+='\n## '+i+'　'+cat+'\n\n'+''.join('- ['+label(p)+']('+p+')\n' for p in fs)
 page+=f'<section><h3>{i}　{cat}</h3>'+''.join(f'<a href="{p}">{html.escape(label(p))}　<b>{P(p).suffix[1:].upper()}</b></a>' for p in fs)+'</section>'
foot='内部研究资料。含旧实验的本地路径与原始收据，请勿将整包直接对外发布。论文与汇报材料需由作者确认。'
page+='</div><p>数据主表共 '+str(len(e))+' 行，归档统计校验见 <a href="logs/portable.log">复算记录</a>。<a href="Thesis_SHA256SUMS">SHA256 清单</a></p><aside>'+foot+'</aside></main></html>'
P('Thesis_Preparation_Overview.md').write_text(md+'\n'+foot+'\n')
P('Thesis_Preparation_Overview.html').write_text(page)
print('indexed',sum(map(len,files.values())),'files and',len(e),'evidence rows')
