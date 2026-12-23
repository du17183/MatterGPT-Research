import os,shutil,hashlib,zipfile,json,html,re
from pathlib import Path as P
from urllib.parse import quote,unquote
from html.parser import HTMLParser
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def sums(ls):return ''.join(sha(f)+'  '+f.as_posix()+'\n' for f in sorted(ls))
def paths(ds):return [p for d in ds.split() for p in P(d).rglob('*') if p.is_file() and not any(x.startswith('.') or x=='__pycache__' for x in p.parts)]
def zipout(name,ls):
 with zipfile.ZipFile(name,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in sorted(ls):
   assert p.is_file() and not p.is_symlink()
   z.write(p,p.as_posix())
  z.writestr('SHA256SUMS',sums(ls))
 with zipfile.ZipFile(name) as z:assert z.testzip()==None
 print(name,len(ls),P(name).stat().st_size)
aliases={'01_Mock_Review_Response.md':'Phase2_Review_Response.md'}
for pre in ['02_C2_Component_Ablation.md','02_C2_Component_Results.csv','03_B3_Q_Code_Lineage.md','03_B3_Contribution_Assessment.md','04_B3_Final_Experiment_Table.csv','05_Cross_Device_Reproduction.md','05_Mismatch_93_Analysis.csv','09_Reference_Verification.csv','12_R3_Mock_Blind_Review.md','12_R3_Revision_Response.md','12_R3_Remaining_Risks.md']:
 aliases[pre]=pre[3:]
for a,b in aliases.items():shutil.copyfile(a,b)
core=set(paths('chapters tables appendix frontmatter algorithms images figures figure_sources figure_data'))|{P(k) for k in ['thesis_revision3.tex','ustbthesis.cls','compile.sh','references.bib','references.tex','README.md']}
lite=P('thesis_revision3_latex.zip')
full=P('thesis_revision3_complete.zip')
zipout(lite,core)
B=set(paths('scripts raw results logs'))|{P('bibliography')/x for x in ['r2.bib','r2.tex','sources.json']}
B|={f for f in P('.').iterdir() if f.suffix in ('.md','.csv','.pdf','.tex','.docx','.bib','.sh','.cls') and f.is_file()}|core|{lite}
def ah(x,t=None):
 s=str(x)
 return '<a href="'+quote(s,safe='/#=')+'">'+html.escape(t or s)+'</a>'
def card(x,t,sub):return '<a class="card" href="'+x+'"><b>'+t+'</b><small>'+sub+'</small></a>'
def listing(files):
 return ''.join('<li>'+ah(f)+'<span>'+format(f.stat().st_size/1024,'.1f')+' KB</span></li>' for f in sorted(files))
page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>材料逆向生成研究 · R3 审阅索引</title><style>
*{box-sizing:border-box}body{background:#f4f5f1;color:#152f3b;font:16px/1.7 system-ui,"Noto Sans CJK SC",sans-serif;margin:0}main{max-width:1060px;margin:auto;padding:30px 5% 85px}header{border-top:5px solid #006858;padding:20px 0 14px}small,span,footer{color:#49616a;font-size:.86rem}h1{font:700 clamp(31px,5vw,54px)/1.28 "Noto Serif CJK SC",serif;margin:18px 0 12px}h2{font-size:1.3rem;margin:35px 0 12px}p{max-width:52em}a{color:#075f53;text-underline-offset:4px;text-decoration-thickness:1px;overflow-wrap:anywhere}a:hover{color:#923a11}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(195px,1fr));gap:10px}.card,.ev{border:1px solid #d0ded9;background:white;border-radius:8px;padding:17px;text-decoration:none}.card:first-child{background:#09394a;color:white}.card:first-child small{color:#dcece9}.card small,.ev small{display:block}.ev strong{font-size:1.7rem;color:#096251}.ev p{font-size:15px}.ev img{display:block;width:100%;max-height:260px;object-fit:contain}ol{padding-left:1.5em}ol li{padding:5px 0}ol small{margin-left:14px}aside{margin:20px 0;background:#e7eee8;padding:13px 21px;border-left:4px solid #087062}ul{padding:0;margin:0}ul li{display:flex;justify-content:space-between;gap:16px;padding:6px 0;border-bottom:1px solid #e4e7e6;font-size:14px}li span{white-space:nowrap}details{padding:9px 14px;margin:6px 0;background:white}summary{cursor:pointer;font-weight:600}input{padding:12px;width:100%;border:1px solid #c0d1c9;background:white;font:inherit;border-radius:4px}footer{margin-top:26px}li[hidden]{display:none}</style>
<main><header><small>北京科技大学硕士学位论文　/　内部审阅　/　2026.12.23</small><h1>材料逆向生成研究</h1><b>Research on Inverse Materials Generation</b><p>R3 · 111 页 · 六章 · 20 幅图 · 27 张表 · 2 个算法 · 43 条文献</p></header><div class="grid">"""
page+=card('thesis_revision3.pdf','阅读 PDF','学校模板 · 排版基准')+card('thesis_revision3.docx','编辑 Word','公式、文字与表格')+card('thesis_revision3_latex.zip','LaTeX 源码包','离线编译 · 含可编辑图件')+card('R3_Final_Decision.md','复审结论','建议进入导师审阅')+'</div>'
page+='<aside>原模拟评审的 7 条定位意见已回应。5 条完成，2 条仍需核实培养要求与发布权限。原始数据和内部审查材料未作外发脱敏。'+ah('01_Revision_Tracking.csv','查看逐条记录')+'　'+ah('R3_Remaining_Risks.md','剩余风险')+'</aside>'
page+='<h2>按章节阅读</h2><ol>'
for i,(t,n) in enumerate(zip(['绪论','相关理论与技术基础','基于动态拓扑约束的材料结构自回归生成方法','面向晶体结构重构的保序批量几何求值与有限差分优化方法','材料逆向生成系统与综合实验','总结与展望'],[25,33,41,59,77,89]),1):
 page+='<li>'+ah('thesis_revision3.pdf#page='+str(n),t)+' <small>PDF 第 '+str(n)+' 页　'+ah('chapters/chapter%d.tex'%i,'源码')+'</small></li>'
page+='</ol><h2>如何理解核心实验</h2><div class="grid">'
for v,u,p,f,link,title in [('20.67 个百分点','条件解码 · 合理率增量','128 个目标上，合理 CIF 从 2,130 增至 2,765。另做 1,152 条四臂实验。有效结构内部均距未显示明确增加。','factor','02_C2_Component_Ablation.md','四臂消融'),('28.07%','同点批量几何 · 局部降时','固定归约后实测。传至完整重构的降幅为 1.57% 和 1.79%，两区间均跨零。强化 NumPy 能复现已测数值。','19','04_B3_Independent_Effect.md','强对照与归因'),('298 / 391','双合理结构 · 双向匹配','93 对未匹配，77 对双向缺少晶格映射。未保存首次求解分歧，无法锁定底层原因。','cross','05_Cross_Device_Reproduction.md','跨机差异')]:
 page+='<article class="ev"><small>'+u+'</small><strong>'+v+'</strong><p>'+p+'</p><a href="figures/'+f+'.pdf"><img src="figures/'+f+'.svg" alt="'+u+'"></a>'+ah(link,title)+'</article>'
page+='</div><p>固定资源重放的吞吐由 70.50 降至 52.92 份/分。另一组冷启动实验对固定共享配置提升 26.55%，对优化后的强参照仅有小幅增量。两种实验分开报告。</p>'
page+='<h2>核查入口</h2><p>'+'　'.join(ah(x,t) for x,t in [('Master_Evidence_Table.csv','总证据表'),('Phase2_Review_Response.md','整改答复'),('R3_Mock_Blind_Review.md','内部模拟复审'),('R3_Revision_Response.md','修订记录'),('Reference_Verification.csv','文献核查'),('R3_Visual_Inspection.md','逐页检查'),('Reproduction_Commands.md','复现命令'),('SHA256SUMS','文件校验')])+'</p>'
page+='<h2>内部交付文件</h2><input id="q" placeholder="按文件名或路径查找" aria-label="文件搜索">'
for k in ['根目录','chapters','frontmatter','figures','figure_sources','figure_data','tables','algorithms','appendix','images','bibliography','scripts','results','logs','raw']:
 fs=[p for p in B if (p.parent==P('.') if k=='根目录' else p.parts[0]==k)]
 page+='<details'+(' open' if k=='根目录' else '')+'><summary>'+k+' · '+str(len(fs))+'</summary><ul>'+listing(fs)+'</ul></details>'
page+='''<footer>完整归档文件名为 thesis_revision3_complete.zip。归档内部仅列实际随附文件，校验表不对自身取摘要。页面仅访问本地文件。</footer></main><script>document.getElementById('q').oninput=function(){const s=this.value.trim().toLowerCase();for(let d of document.querySelectorAll('details')){let n=0;for(let l of d.querySelectorAll('li')){l.hidden=!l.innerText.toLowerCase().includes(s);if(!l.hidden)n++}d.hidden=n==0;d.open=!!s&&n>0}}</script></html>'''
page=page.replace('l.innerText.toLowerCase()','l.textContent.toLowerCase()')
for x in re.findall('(?:href|src)="([^"]+)"',page):
 f=P(unquote(x.split('#')[0]))
 assert f in B or str(f)=='SHA256SUMS',str(f)
P('index.html').write_text(page)
B.add(P('index.html'));zipout(full,B)
P('index.html').write_text(page.replace('完整归档文件名为 thesis_revision3_complete.zip。',ah(full,'打开内部完整归档（含实验记录）')+'。'))
P('SHA256SUMS').write_text(sums(B|{full}))
print('checksums',len(B)+1)
