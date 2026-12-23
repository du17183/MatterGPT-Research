"""Record source fingerprints and whole-document navigation information. Run in the original project."""
from pathlib import Path as P
import hashlib,os,zipfile,subprocess,csv,re
import xml.etree.ElementTree as ET
R,T,B,D,U,A,F,UP=[P(os.environ[k]) for k in ['R','T','B','D','U','A','F','UP']]
old=R/'outputs/Thesis_R4/revised';aux=old.parent/'tmp'
M={'R4正文':(old,'thesis_revision4.pdf thesis_revision4.docx thesis_revision4*.zip *.bib *.cls *.tex chapters/*.tex algorithms/*.tex frontmatter/*.tex appendix/*.tex tables/*.tex docs/*.md evidence/*.csv'),
'校本模板与补充':(aux,'master.docx latex-使用说明.txt latex/*/模板/*.cls latex/*/模板/*.tex latex/*/模板/contents/*.tex supplied/*.pdf supplied/*.md'),
'定题':(T,'*.md raw/frozen/*.py raw/*_raw.csv results/P406/*.csv'),
'竞争力':(D,'*.md'),'数值专项':(B,'*.md src/stats.py'),
'原始生成与统计':(U,'src/*.py manifests/*.csv manifests/*targets.json manifests/*requests.json data/test/generated.json data/test/pools.json data/test/selected_by_target_seed.csv'),
'权重与算法':(A,'P26*/src/alternative26.py P26*/src/structures26.py P107*/src/benchmark.py P108*/inference/scheduler_interface.py P401*/src/kernel.py P401*/src/objective_budget_validated.py P115*/src/analyze115.py P100*/manifests/vocabulary.json'),
'原版表示与模型':(UP,'src/slices/core.py src/slices/utils_wyckoff.py MatterGPT/1_train_generate/model.py')}
out=[]
for kind,(base,patterns)in M.items():
 for f in sorted(set(y for pat in patterns.split()for y in base.glob(pat))):
  if not f.is_file():continue
  dat=f.read_bytes();ext=f.suffix
  info='';n=''
  if ext=='.docx':
   doc=ET.fromstring(zipfile.ZipFile(f).read('word/document.xml'))
   texts=[''.join(t.text or '' for t in p.iterfind('.//{*}t'))for p in doc.iterfind('.//{*}p')]
   n=len(''.join(texts));info=' '.join(k+'='+str(len(doc.findall('.//{*}'+k))) for k in ['p','tbl','oMath','sectPr'])
  elif ext=='.pdf':
   s=subprocess.check_output(['pdftotext','-layout',str(f),'-'],stderr=subprocess.DEVNULL).decode()
   info='pages='+str(s.count(chr(12)));n=len(s)
  elif ext!='.zip':
   s=dat.decode('utf-8-sig',errors='replace');n=len(s);info='lines='+str(s.count(chr(10)))
  out.append([kind,str(f.relative_to(R)),len(dat),hashlib.sha256(dat).hexdigest(),n,info])
with open('results/source_map.csv','w',encoding='utf-8-sig') as h:
 w=csv.writer(h);w.writerow(['材料','原项目相对路径','字节数','SHA256','解码长度','文本结构']);w.writerows(out)
print('files',len(out))
for x in out:
 if x[1].endswith(('.docx','.pdf')):print(x[1],*x[4:])

