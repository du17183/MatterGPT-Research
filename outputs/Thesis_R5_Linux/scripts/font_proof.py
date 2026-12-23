"""Run after build_all.sh on the same machine. Font and anonymity verification."""
import csv,re,zipfile,subprocess as sp,os,json
from pathlib import Path as P
from xml.etree import ElementTree as ET
def run(*cmd):return sp.check_output(cmd,stderr=sp.DEVNULL).decode()
def write(n,rows):
 with open('results/'+n+'.csv','w',encoding='utf-8-sig') as f:csv.writer(f).writerows(rows)
fontset=json.loads(P('build/font-list.json').read_text())
P('results/FontList.json').write_text(json.dumps(fontset,indent=2,ensure_ascii=False))
print('font mode',fontset['effective'])
for r in fontset['faces']:
 sel=run('fc-match','-f','%{file}',r['request'])
 candidates=run('fc-scan','--format','%{family}|%{style}\n',sel).splitlines()
 assert any(q.split('|')[0]==r['family'] for q in candidates)
 print(r['request'],'=>',r['family'],r['file'],'verified',r['verified'])
P('build/proof.tex').write_text(r"""\InputIfFileExists{build/fontmode.tex}{}{}
\documentclass{ustbthesis}
\begin{document}
\pagestyle{empty}
\begin{center}
{\heiti\zihao{-3}北京科技大学硕士学位论文}\\[4mm]
{\bfseries Research on Inverse Materials Generation}
\end{center}
\bigskip
{\heiti\zihao{4}1.1\quad 材料逆向生成研究}\par\medskip
{\songti\zihao{-4}正文用字。MatterGPT 从指定端点开始续写周期图。保序批量有限差分在求解过程中保留每个扰动点的目标项累加次序。}\par
\bigskip
{\songti\zihao{5}页眉示例　北京科技大学硕士学位论文}\par
{\heiti\zihao{5}图 3-1　端点引用与节点覆盖约束}\par
\bigskip
{\songti\zihao{-4}西文字形与数字}\par
Regular 0123456789 ABC abc 69.34\% 90.01\% \par
\textbf{Bold 0123456789 ABC abc}\par
\textit{Italic 0123456789 ABC abc}\par
\textbf{\textit{Bold Italic 0123456789 ABC abc}}\par\bigskip
{\songti 正文与页眉 材料逆向生成研究} Sample 123\\
{\heiti 标题与题注 节点覆盖} \textbf{Structure}\\
\textit{Periodic graph} \textbf{\textit{Geometry}}
\end{document}
""")
run('xelatex','-halt-on-error','-interaction=nonstopmode','-output-directory=build','build/proof.tex')
P('results/font_sample.pdf').write_bytes(P('build/proof.pdf').read_bytes())
print('XeLaTeX proof\n',run('pdffonts','build/proof.pdf'))
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
allfonts=[['render','font','embedded','subset','unicode']];pg=[['render','page','text_fonts','text_runs','header_examples','first_text','latin_sample']]
for blind in [0,1]:
 name='thesis_revision5'+('_blind' if blind else '')
 with zipfile.ZipFile(name+'.docx') as z:
  raw='\n'.join(z.read(p).decode() for p in z.namelist() if p.endswith(('.xml','.rels')))
  assert not re.search('w:vanish|w:ins |w:del |w:webHidden|w:commentReference|/home/|file:/|research-user|计算机科学与技术',raw)
  ext=re.findall(r'<Relationship [^>]*Target="([^"]+)" TargetMode="External"',raw)
  assert all(t.startswith(('https://','http://')) for t in ext)
  print('external targets',len(ext))
  doc=ET.fromstring(z.read('word/document.xml'))
  assert len(doc.findall('.//{*}inline'))==22 and len(doc.findall('.//{*}anchor'))==4
  images=[p for p in z.namelist() if p.startswith('word/media/')]
  assert len(images)==22
  picts={z.read(t) for t in images}
  assert all(P('build/fig',t.stem+'.png').read_bytes() in picts for t in P('figures').glob('*.pdf'))
  count=0
  for p in doc.iter(W+'p'):
   t=p.find('./'+W+'pPr/'+W+'pStyle')
   if t is not None and t.get(W+'val') in ['Heading2','Heading3']:
    spacing=p.find('./'+W+'pPr/'+W+'spacing')
    assert spacing.get(W+'before')==spacing.get(W+'after')=='260'
    count+=1
  print(name,'two levels with before and after 13 pt',count,'all 22 embedded images identical to fresh raster, 4 template shapes')
  assert count>25
 for tag,loc in [('XeLaTeX',''),('Writer','tmp/')]:
  p=loc+name+'.pdf'
  if not P(p).exists():continue
  info=run('pdfinfo',p)
  assert not re.search(r'Author:\s+\S+|research-user|/home/|file:/',info)
  n=int(re.search('Pages: +([0-9]+)',info)[1])
  for row in run('pdffonts',p).splitlines()[2:]:
   cols=row.split()
   assert cols[-5]=='yes',row
   allfonts.append([p,cols[0],*cols[-5:-2]])
  text=run('pdftohtml','-xml','-stdout','-i','-hidden',p)
  fonts={}; pages=re.findall('<page number="(\\d+)".*?>(.*?)</page>',text,re.S)
  assert len(pages)==n
  for i,t in pages:
   for k,v in re.findall('<fontspec id="(\\d+)".*?family="([^"]+)"',t):fonts[k]=v.split('+')[-1]
   fs=set();hs=[];ts=[];lat=[]
   for top,idx,x in re.findall('<text top="(-?\\d+)".*?font="(\\d+)"[^>]*>(.*?)</text>',t,re.S):
    txt=re.sub('<[^>]*>','',x).strip()
    if not txt:continue
    font=fonts[idx];fs.add(font)
    r=txt[:14]+' / '+font
    if int(top)<100:hs.append(r)
    if re.search('[A-Za-z]{3}',txt):lat.append(r)
    ts.append(r)
   pg.append([p,i,' | '.join(sorted(fs)),len(ts),' | '.join(hs)[:65],' | '.join(ts[:5])[:160],' | '.join(lat[:2])[:80]])
  print(tag,p,n,'pages, all listed fonts embedded')
  urls=run('pdfinfo','-url',p)
  assert not re.search(r'/home/|file:/|research-user',urls)
write('embedded_fonts',allfonts);write('font_per_page',pg)
print('font records',len(allfonts)-1,'physical pages',len(pg)-1)

