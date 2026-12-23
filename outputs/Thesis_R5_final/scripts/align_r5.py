"""Text-layer cross checks, not OCR. Optional Word preview requires LibreOffice render in tmp/."""
import re,csv,zipfile,subprocess,unicodedata
from pathlib import Path as P
import xml.etree.ElementTree as ET
def clean(x):return re.sub('[^0-9A-Za-z\u4e00-\u9fff]','',unicodedata.normalize('NFKC',x)).lower()
def han(x):return re.sub('[^\u4e00-\u9fff]','',unicodedata.normalize('NFKC',x))
def pages(path):return subprocess.check_output(['pdftotext','-layout',str(path),'-']).decode().split('\f')[:-1]
source=[(p.name,x)for pat in ['frontmatter/abstracts.tex','chapters/*.tex','appendix/*.tex','tables/*.tex','algorithms/*.tex']for p in sorted(P('.').glob(pat)) for x in re.findall(r'[\u4e00-\u9fff]{8,}',re.sub(r'(?m)^%.*','',p.read_text()))]
allrows=[]
for b in [0,1]:
 stem='thesis_revision5'+('_blind'if b else '')
 with zipfile.ZipFile(stem+'.docx')as z:
  doc=ET.fromstring(z.read('word/document.xml'));body=''.join(x.text or ''for x in doc.iterfind('.//{*}t'))
 for tag in ['pdf','Word','WordXML']:
  if tag=='WordXML':text=han(body)
  else:
   f=P('tmp' if tag=='Word' else '.')/(stem+'.pdf')
   if not f.exists():continue
   pg=pages(f)
   text=han(''.join('\n'.join(l for l in p.splitlines() if l.strip()not in ('北京科技大学硕士学位论文','材料逆向生成研究'))for p in pg))
   entries=[]
   for line in '\n'.join(pg[10-4*b:15-4*b]).splitlines():
    found=re.match(r'^(.*?)\s*(?:\.\s*){1,}([IVX]+|[0-9]+)\s*$',line)
    if found:
     title,num=found.groups()
     j=int(num)+20 if num.isdigit()else {'I':7,'III':9,'VII':13,'IX':15,'XI':17,'XIII':19}[num]
     label=re.sub('^(图|表)?[0-9]+[-.][0-9]+','',clean(title))
     present=han(title) in han(pg[j-4*b-1]) if han(title) else clean(title) in clean(pg[j-4*b-1])
     entries.append([stem,tag,title.strip(),num,j-4*b,int(present)])
   allrows+=entries
   print(stem,tag,'entries',len(entries),'check separately',[(x[2],x[3])for x in entries if not x[-1]][:6])
  miss=[(p,x[:36])for p,x in source if x not in text]
  print(stem,tag,'continuous Chinese strings',len(source),'absent',len(miss),miss[:6])
with open('results/contents_checks.csv','w',encoding='utf-8-sig')as h:
 w=csv.writer(h);w.writerow(['edition','engine','entry','printed','actual','zh_found']);w.writerows(allrows)
