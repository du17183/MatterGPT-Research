"""Compare identifiers and metadata in the delivered edition, using frozen bibliographic records."""
from pathlib import Path as P
import csv,json,re,unicodedata,collections
def norm(x):return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',str(x).lower()))
rows=list(csv.DictReader(open('docs/Reference_Verification.csv',encoding='utf-8-sig')))
tex=P('references.tex').read_text();bib=P('references.bib').read_text()
extras={'gerber':'正式期刊页范围 352–358，登记仅有起页。','diffcsp':'按 NeurIPS 2023 录列卷 36。','algorithm778':'正副题合并，保留算法编号。','bootstrap':'采用首版纸本 1993。电子记录 1994，未将其 DOI 混入纸本。','ieee754':'按标准编号 754-2019 标年。','cdvae':'ICLR 2022，预印本作访问入口。','nucleus':'ICLR 2020，预印本作访问入口。','mattergpt':'按 2408.07608v1，架构与输入以本地代码复核。','mattersim':'按 2405.04967v2，仅作势模型出处。','scipysrc':'按 v1.16.3 代码快照，网页抓取存在访问限制。','scipymap':'1.16.2 接口教程。与本地版本分开。','scipyfn':'1.16.2 接口说明。'}
links={'diffcsp':'https://papers.nips.cc/paper_files/paper/2023/hash/38b787fc530d0b31825827e2cc306656-Abstract-Conference.html','nucleus':'https://openreview.net/pdf/fe5e0a4c8461032e7d2c289a34236bb349b1b38a.pdf','cdvae':'https://openreview.net/pdf?id=03RLpj-tc_','bootstrap':'https://www.routledge.com/An-Introduction-to-the-Bootstrap/Efron-Tibshirani/p/book/9780412042317'}
with open('docs/Reference_Audit.csv','w',encoding='utf-8-sig')as f:
 w=csv.writer(f);w.writerow(['编号','键','题名','正文位置','证据类别','字段对照','来源或版本入口','采用依据','支持范围'])
 for r in rows:
  k=r['文献键'];m=P('docs/metadata/'+k+'.json')
  block=tex.split(r'\bibitem{'+k+'}')[1].split(r'\bibitem')[0];bb=bib.split('{'+k+',',1)[1].split('\n@')[0]
  fields=[]
  if m.exists():
   z=json.loads(m.read_text());kind='原始登记数据'
   title=norm(z['title']+z.get('subtitle',[]))
   if title!=norm(r['标题']):fields.append('题名')
   if r['DOI']:
    assert z['DOI'].lower()==r['DOI'].lower()
    if r['DOI'].lower() not in block.lower() or r['DOI'].lower() not in bb.lower():fields.append('DOI 显示位置')
   for a,b in [('卷','volume'),('期','issue'),('页或编号','page')]:
    v=z.get(b,z.get('article-number') if b=='page' else '')
    if r[a] and norm(r[a])!=norm(v):fields.append(a)
   y=z.get('published',{}).get('date-parts',[['']])[0][0]
   if r['年']!=str(y):fields.append('年份')
   for auth in z.get('author',[])[:3]:
    if 'family'in auth and norm(auth['family']) not in norm(r['作者']):fields.append('署名 '+auth['family'])
  else:kind='会议、预印本、软件或数据库原始页面'
  url=links.get(k,r['核查入口'] if 'api.crossref.org'not in r['核查入口']else 'https://doi.org/'+r['DOI'])
  if fields:print(k,fields)
  w.writerow([r['顺序'],k,r['标题'],r['正文位置'],kind,('需按来源判读 '+'、'.join(fields))if fields else ('登记字段未检出冲突' if m.exists()else '按版本页面核对'),url,extras.get(k,r['范围与限制']),r['引用用途']])
assert len(rows)==len(set(x['文献键']for x in rows))==44
print('entries',len(rows),'registry',len(list(P('docs/metadata').glob('*.json'))),'keys in text',sum(1+r['正文位置'].count('；')for r in rows))
