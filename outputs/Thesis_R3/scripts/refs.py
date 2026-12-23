from pathlib import Path as P
import re,json,csv,html
b=P("bibliography")
def rd(n):return (b/n).read_text()
urls=json.loads(rd('sources.json'))
doc='\n'.join(p.read_text() for p in sorted(P('chapters').glob('*.tex')))
keys=list(dict.fromkeys(k for s in re.findall(r'\\cite\{([^}]+)\}',doc) for k in s.split(',')))
head=rd('r2.tex').split('\\bibitem')[0]
tx=dict(re.findall(r'\\bibitem\{(\w+)\}\s*(.+)',rd('r2.tex')))
old={k:(t,dict(re.findall(r'(\w+) = \{(.*)\},?',x))) for t,k,x in re.findall(r'@(\w+)\{(\w+),(.+?)\n\}',rd('r2.bib'),re.S)}
extra=dict(scipysrc='Numerical differentiation utilities in scipy.optimize (v1.16.3)',scipymap='Optimization tutorial: Parallel execution support (1.16.2)',scipyfn='Minimize, method L-BFGS-B (1.16.2)')
roles={}
for ks,r in [('mp gnome alexandria','材料数据与外部目标来源'),('cdvae diffcsp mattergen flowmm crystalflow','连续生成与条件结构预测'),('cif crystallm eon slices mattergpt crystalformer wyckoff','晶体表示、生成接口和几何恢复'),('transformer nucleus picard gcd xgrammar mtp specdec','解码基础、约束与加速'),('gfnff nequip alignn pymatgen','结构处理与代理方法'),('lbfgsb algorithm778 fornberg curtis gerber scipy scipyfn scipymap numpy scipysrc','求解器、差分、计算接口'),('ieee754 goldberg reprosum collange','浮点模型与可复现归约'),('bootstrap','区间估计'),('maxsum farthest','集合选择及距离目标')]:
 for k in ks.split():roles[k]=r
def esc(s):return s.replace('&',r'\&')
def bib(t,k,m):return '@'+t+'{'+k+',\n'+',\n'.join('  '+a+' = {'+v+'}' for a,v in m.items() if v)+'\n}\n'
def doi(d):return r' \mbox{\href{https://doi.org/'+d+r'}{DOI: \nolinkurl{'+d+'}}}.'
rows=[];bs={}
for k in keys+['archive']:
 src=urls.get(k,'本地 git 标签 2d6997998dbd9abfc72d74a716874d48c7a516f9')
 note='Crossref 注册元数据，文章号或页码按出版物'
 if k in old:
  t,m=old[k];m['urldate']='2026-12-23'
  if k=='bootstrap':
   tx[k]=tx[k].split(r' \mbox')[0];m.pop('doi');m.pop('url');note='沿用纸本1993年。电子 DOI 登记1994年，未混列'
  elif k=='archive':note='只核实本地标签，未证实外部可得性，退出论文参考文献'
  elif k=='mattergpt':note='arXiv v1，按所用2024预印本引用，未推断期刊版本'
  elif k in ['cdvae','nucleus']:note='预印本页与 ICLR 会议版本区分，无页码'
  elif k in ['mtp','specdec','xgrammar','transformer','alexandria']:note='会议或数据库官网，以对应版本为准，缺少的编号不补造'
  if k=='reprosum':m['pages']='1--49';tx[k]=tx[k].replace('46(3): 22.', '46(3): 22, 1--49.')
  if k=='alexandria':m['year']=''
  tx[k]=tx[k].replace('2026-12-10','2026-12-23')
 elif k in extra:
  t='misc';m=dict(author='{SciPy Developers}',title=extra[k],url=src,urldate='2026-12-23',howpublished='SciPy')
  tx[k]='SciPy Developers. '+extra[k]+r'[EB/OL]. \href{'+src+r'}{SciPy} [2026-12-23].';note='官方版本化文档或对应源码，日期为查阅日'
 elif k=='flowmm':
  t='inproceedings';m=dict(author='Miller, Benjamin Kurt and Chen, Ricky T. Q. and Sriram, Anuroop and Wood, Brandon M.',title='FlowMM: Generating Materials with Riemannian Flow Matching',year='2024',booktitle='Proceedings of the 41st International Conference on Machine Learning',volume='235',pages='35664--35686',url=src)
  tx[k]='MILLER BK, CHEN RTQ, SRIRAM A, et al. '+m['title']+'[C]//'+m['booktitle']+', 2024, 235: 35664--35686. '+r'\url{'+src+'}.';note='PMLR 正式会议录'
 else:
  z=json.loads(rd(k+'.json'));z=z.get('message',z)
  t='inproceedings' if k=='maxsum' else 'article'
  authors=z['author'];name=lambda a:a['family'].upper()+' '+''.join(x[0].upper() for x in re.split(r'[\s.-]+',a['given']) if x)
  au=', '.join(map(name,authors[:3]))+(', et al' if len(authors)>3 else '')
  y=str(z.get('published-print',z['published'])['date-parts'][0][0]);title=esc(html.unescape(re.sub('<.*?>','',z['title'][0])));v=z.get('volume','');iss=z.get('issue','')
  journal=esc(z['container-title'][0]);pages=z.get('page',z.get('article-number','')).replace('-','--')
  if k=='gerber':pages='352--358';src='https://journal.r-project.org/articles/RJ-2019-030/';note='R Journal 正式 BibTeX 补齐结束页'
  if k=='maxsum':journal='Proceedings of the 31st ACM Symposium on Principles of Database Systems'
  d=z['DOI'];m=dict(author=' and '.join(a['family']+', '+a['given'] for a in authors),title=title,year=y,volume=v,number=iss,pages=pages,doi=d,url='https://doi.org/'+d);m['booktitle' if k=='maxsum' else 'journal']=journal
  tx[k]=au+'. '+title+('[C]//' if k=='maxsum' else '[J]. ')+journal+', '+y+(', '+v if v else '')+('('+iss+')' if iss else '')+': '+pages+'.'+doi(d)
 if k in keys:bs[k]=bib(t,k,m)
 cite=re.search(r'[^。\n]*\\cite\{[^}]*\b'+k+r'\b[^}]*\}[^。\n]*',doc)
 rows.append([keys.index(k)+1 if k in keys else '-',k,'R2' if k in old else '新增',t,m.get('author'),m.get('title'),m.get('journal') or m.get('booktitle') or m.get('publisher') or m.get('howpublished'),m.get('year'),m.get('volume'),m.get('number'),m.get('pages'),m.get('doi'),src,note,roles.get(k),cite[0] if cite else '-'])
assert set(old)-set(keys)=={'archive'}
P("references.tex").write_text(head+''.join('\\bibitem{'+k+'}\n'+tx[k]+'\n' for k in keys)+'\\end{thebibliography}\n\\endgroup\n')
P("references.bib").write_text('\n'.join(bs.values()))
P("03_B3_Related_Work.bib").write_text('\n'.join(bs[k] for k in 'slices eon gfnff nequip lbfgsb algorithm778 fornberg curtis gerber scipy scipyfn scipymap scipysrc numpy ieee754 goldberg reprosum collange'.split()))
with open('09_Reference_Verification.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow('序号 键 版本 类型 作者 标题 刊会或来源 年 卷 期 页或编号 DOI 核查入口 范围与限制 引用用途 正文首次对应'.split());w.writerows(rows)
print(len(keys),set(keys)-roles.keys())
