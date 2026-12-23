"""Run from the rebuilt sourcehan project. Table of PDF, DOCX and plot checks."""
import csv,json,re,hashlib,subprocess as sp,zipfile,collections,html
from pathlib import Path as P
from xml.etree import ElementTree as ET
from PIL import Image,ImageDraw
def rows(n):return list(csv.DictReader(open(n,encoding='utf-8-sig')))
def write(n,x):
 with open('results/'+n+'.csv','w',encoding='utf-8-sig',newline='')as f:csv.writer(f).writerows(x)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert json.loads(P('build/font-list.json').read_text())['effective']=='sourcehan'
figs=rows('docs/Figures.csv')
result=[['图','汉字','非公式汉字所用字体','非公式拉丁或数字字体','已解析字体','SVG SHA256','PDF SHA256']]
board=Image.new('RGB',(1920,8*405),'#ddd')
for i,fig in enumerate(figs):
 f=P(fig['可编辑图'])
 jobs=json.loads(P('build','draw_fonts_'+f.stem+'.json').read_text())
 actual=' '.join(sorted(set(k.split(' | ')[1] for k in jobs)))
 ha={k.split(' | ')[1]:v for k,v in jobs.items()if k.startswith('han |')}
 la={k.split(' | ')[1]:v for k,v in jobs.items()if k.startswith('latin |')}
 assert all(t.startswith('SourceHanSansSC-') for t in ha) and all(t.startswith('TimesNewRoman') for t in la),(f,ha,la)
 assert 'SourceHanSansSC' in actual and (not la or 'TimesNewRoman' in actual),(f,actual)
 assert 'Source Han Sans SC' in f.read_text() and 'Times New Roman' in f.read_text() and '<text 'in f.read_text()
 assert not re.search('Noto Sans CJK|Fandol|SimHei',f.read_text())
 result.append([fig['编号'],sum(ha.values()),' / '.join(ha) or '无汉字',' / '.join(la),actual,digest(f),digest(f.with_suffix('.pdf'))])
 img=Image.open('build/fig/'+f.stem+'.png').convert('RGBA')
 bg=Image.new('RGB',img.size,'white');bg.paste(img,mask=img.getchannel(3))
 pane=Image.new('RGB',(636,401),'white')
 bg.thumbnail((614,362),Image.Resampling.LANCZOS);pane.paste(bg.convert('L'),((636-bg.width)//2,27+(362-bg.height)//2))
 ImageDraw.Draw(pane).text((10,3),'Fig. '+fig['编号'][1:],fill='#222',font_size=19)
 board.paste(pane,((i%3)*640,(i//3)*405))
assert len(result)==23
board.save('results/figures_gray.jpg',quality=94)
write('sourcehan_figures',result)
print('22 fresh SVG and PDF drawings. Han text in',sum(1 for r in result[1:] if r[1]),'drawings, all in Source Han Sans SC. Alphabetic/numeric ticks and labels checked separately from math.')
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
han=re.compile(r'[\u3400-\u9fff]')
runs=[['文档','实际页','字体名','汉字数','提取片段']]
for name in ['thesis_revision5','thesis_revision5_blind']:
 with zipfile.ZipFile(name+'.docx') as z:
  m=collections.Counter()
  for fname in z.namelist():
   if not re.match(r'word/(document|styles|header\d+|footer\d+)\.xml$',fname):continue
   rr=ET.fromstring(z.read(fname))
   for x in rr.iter(W+'rFonts'):
    if W+'eastAsia' in x.attrib:m[x.attrib[W+'eastAsia']]+=1
  print(name,'Word OOXML eastAsia references',dict(m))
  assert set(m).issuperset({'Source Han Serif SC','Source Han Sans SC'})
 for pref in ['','tmp/']:
  doc=pref+name+'.pdf'
  tx=sp.check_output(['pdftohtml','-q','-xml','-fontfullname','-nomerge','-stdout','-i','-hidden',doc]).decode()
  fonts={};num=collections.Counter();ex=collections.Counter()
  for i,body in re.findall(r'<page number="(\d+)".*?>(.*?)</page>',tx,re.S):
   for k,v in re.findall(r'<fontspec id="(\d+)".*?family="([^"]+)"',body):fonts[k]=v.split('+')[-1].replace('-Identity-H','')
   sample={};page=collections.Counter()
   for idx,x in re.findall(r'<text .*?font="(\d+)"[^>]*>(.*?)</text>',body,re.S):
    txt=html.unescape(re.sub('<[^>]*>','',x)).strip()
    f=fonts[idx];n=len(han.findall(txt))
    if 'CJK' in f:ex[txt]+=1
    if not n:continue
    if f not in sample:sample[f]=txt[:42]
    num[f]+=n;page[f]+=n
   for f,n in page.items():runs.append([doc,i,f,n,sample[f]])
  print(doc,dict(num),'other CJK font tokens',ex.most_common(10))
  assert all(f.startswith(('SourceHanSerifSC-','SourceHanSansSC-')) for f in num) and len(num)>=3
  assert sum(num.values())>15000
write('sourcehan_han',runs)
print('PASS')

