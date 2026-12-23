from pathlib import Path as P
import csv,re,hashlib,json,os
from collections import defaultdict
H=P(os.environ['H'])
data={r['键']:r for r in csv.DictReader(open(H/'Reference_Verification.csv',encoding='utf-8-sig')) if r['键']!='archive'}
data['mattersim']=dict(键='mattersim',类型='预印本',作者='Yang, Han and Hu, Chenxi and Zhou, Yichi and others',标题='MatterSim: A Deep Learning Atomistic Model Across Elements, Temperatures and Pressures',刊会或来源='arXiv 2405.04967v2',年='2024',核查入口='https://arxiv.org/abs/2405.04967v2',范围与限制='2024-05-10 版本，已核题名与作者。只支持势模型背景，松弛结果来自本项目。',引用用途='晶体结构松弛的原子势模型')
loc=defaultdict(list);claim={}
for p in sorted(P('chapters').glob('*.tex')):
 a=0;b=int(p.stem[-1])
 for i,s in enumerate(p.read_text().splitlines(),1):
  if s.startswith(r'\section{'):a+=1
  for m in re.finditer(r'\\cite\{([^}]+)\}',s):
   for key in m[1].split(','):
    loc[key].append('%s.%s（%s 第%d行）'%(b,a,p.name,i))
    claim.setdefault(key,s[s.rfind('。',0,m.start())+1:m.end()])
tex=P('references.tex').read_text()
ids=re.findall(r'\\bibitem\{(\w+)\}',tex)
assert ids==list(loc)==re.findall(r'@\w+\{(\w+),',P('references.bib').read_text())
assert set(data)==set(loc)
D=P('docs/metadata');D.mkdir(exist_ok=True)
with open('docs/Reference_Verification.csv','w',encoding='utf-8-sig')as f:
 w=csv.writer(f);fields=['类型','作者','标题','刊会或来源','年','卷','期','页或编号','DOI','核查入口','范围与限制','引用用途']
 w.writerow(['顺序','文献键',*fields,'正文位置','首处引文片段','依据','归档源摘要 SHA256'])
 for i,key in enumerate(ids,1):
  r=data[key];h=''
  raw=next(iter((H/'bibliography').glob(key+'.*')),None)
  if raw:
   h=hashlib.sha256(raw.read_bytes()).hexdigest()
   if raw.suffix=='.json':
    z=json.loads(raw.read_text())['message']
    if r.get('DOI'):assert r['DOI'].lower().strip()==z['DOI'].lower().strip(),key
    meta={k:z[k] for k in ['title','subtitle','DOI','author','published','publisher','page','issue','volume','article-number','container-title'] if k in z}
    (D/(key+'.json')).write_text(json.dumps(meta,ensure_ascii=False,indent=1))
    method='原项目 Crossref 元数据和现用条目对照'
   else:
    method='原项目保存的论文、会议或官方文档页面及现用条目对照'
  else:method='本轮查阅原始版本'
  if key in ['mattergpt','scipyfn','slices']:method+='，另核原始来源入口'
  w.writerow([i,key,*[r.get(k,'') for k in fields],'；'.join(loc[key]),claim[key],method,h])
print('sources',len(data),'citation occurrences',sum(map(len,loc.values())))

