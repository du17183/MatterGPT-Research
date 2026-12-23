"""Text and caption checks against the physical, independently rendered pages."""
from pathlib import Path as P
import csv,re,subprocess as sp,unicodedata,collections
def c(x):return re.sub('[^A-Za-z0-9\u3400-\u9fff]','',unicodedata.normalize('NFKC',x)).lower()
def zh(x):return re.sub('[^\u3400-\u9fff]','',x)
def extract(f,flag):return sp.check_output(['pdftotext',flag,f,'-']).decode().split('\f')[:-1]
records=list(csv.DictReader(open('results/contents_checks.csv',encoding='utf-8-sig')))
caps={}
for d in ['chapters','tables']:
 for p in P(d).glob('*.tex'):
  s=p.read_text()
  for title,en in re.findall(r'\\bicaption\{([^}]+)\}\{([^}]+)\}',s):
   caps[zh(title)]=(p.name,c(en),s if d=='tables' else '')
assert len(caps)==50
out=[['file','page','key','CN+EN','object','extra check']]
for label,engine in [('thesis_revision5','pdf'),('thesis_revision5_blind','pdf'),('thesis_revision5','Word'),('thesis_revision5_blind','Word')]:
 f=('tmp/' if engine=='Word' else '')+label+'.pdf'
 if not P(f).exists():continue
 items=[v for v in records if v['edition']==label and v['engine']==engine]
 assert len(items)==103 and all(v['zh_found']=='1' for v in items)
 pg=extract(f,'-layout');raw=extract(f,'-raw')
 eqn=re.findall(r'(?m)\(([1-6AB]-\d+)\)\s*$', '\n'.join(pg[20-4*int('blind' in f):]))
 print(f,'printed eqn tokens at line end',len(set(eqn)))
 pics=[]
 if engine=='Word':
  pics=[int(l.split()[0]) for l in sp.check_output(['pdfimages','-list',f]).decode().splitlines()[2:] if l.split()[2]=='image' and int(l.split()[3])>800]
 missing=[]
 for j,line in enumerate(items[53:]):
  n=int(line['actual']);z=pg[n-1];u=raw[n-1]
  t=zh(re.sub(r'^[表图]\s*','',line['entry']))
  file,en,tab=caps[t]
  yes=(en in c(z) or en in c(u))
  check=''
  if tab:
   rows=tab.split('\\midrule')[-1].split('\\bottomrule')[0].strip().splitlines()
   key=zh(rows[-1].split('&')[0])
   if key:check='end row found' if key in zh(z) or key in zh(u) else 'check '+key
   else:check='numerical last row'
  elif pics:check='image on page' if n in pics else 'check pic'
  else:check='vector, see page'
  out.append([f,n,line['entry'],yes,file,check])
  if not yes or 'check' in check:missing.append((n,file,yes,check))
 print('bilingual captions, 50 per file. manual:',missing,'raster images',len(pics))
 for title in ['缓存键包含上述结构状态','条在加约束后得到有效图','系统集成能在给定工作负载上减少成本','原胞中逐位置的元素词','从首边次端点起逐词采样','参考结构用于制备提示','对生成结构检查几何']:
  for i,s in enumerate(pg):
   if title[:5] in zh(s) or title[:5] in zh(raw[i]):
    ids=[m+1 for m in range(i,min(len(pg),i+3)) if title[-4:] in zh(pg[m]) or title[-4:] in zh(raw[m])]
    if ids:print(title,i+1,ids[0]);break
with open('results/bilingual_captions.csv','w',encoding='utf-8-sig')as h:csv.writer(h).writerows(out)

