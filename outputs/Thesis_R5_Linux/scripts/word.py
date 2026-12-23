import re,subprocess as sp,os,sys,zipfile,collections
from pathlib import Path as P
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.enum.table import WD_TABLE_ALIGNMENT as TA,WD_CELL_VERTICAL_ALIGNMENT as VA
from lxml import etree as ET
def read(f):return P(f).read_text()
aux=read('build/tex/thesis_revision5.aux').replace('{}','')
labs=dict(re.findall(r'\\newlabel\{([^}]+)\}\{\{([^}]+)\}',aux))
keys=re.findall(r'\\bibitem\{([^}]+)\}',read('references.tex'))
def sub(s):
 s=re.sub(r'\\(eqref|ref)\{([^}]+)\}',lambda m:('('+labs[m[2]]+')' if m[1]=='eqref' else labs[m[2]]),s)
 s=re.sub(r'\\cite\{([^}]+)\}',lambda m:'['+', '.join(str(keys.index(k)+1) for k in m[1].split(','))+']',s)
 return re.sub(r'\\label\{[^}]*\}','',s)
def h(t):return '\n\n\\section{'+t+'}\n\n'
def cap(t):return '\n\nCAPXXX'+t+'\n\n'
def tab(s):
 return '\n\n'+re.sub(r'\\begin\{tabularx?\}.*\n',lambda m:r'\begin{tabular}{'+(re.search(r'@\{\}([clrX]+)@',m[0])[1].replace('X','l') if 'hspace' not in m[0] else 'll')+'}\n',s[s.index(r'\begin{tabular'):s.index(r'\end{tabular')]).replace(r'\midrule','').replace(r'\toprule','').replace(r'\bottomrule','')+r'\end{tabular}'+'\n\n'
figs=[];tables=[];toc=[]
def inc(m):
 fn=m[1];s=read(fn+'.tex')
 if fn.startswith('algorithms/'):
  t=re.search(r'\\caption\{(.*)\}\\label\{([^}]+)',s)
  out=cap('算法 '+labs[t[2]]+'　'+t[1])
  num=0;depth=0
  for a in s.splitlines():
   z=re.match(r'\\(REQUIRE|ENSURE|FOR|IF|ENDIF|ENDFOR|STATE)\b(.*)',a)
   if not z:continue
   op=z[1];msg=z[2].strip()
   if op in ['IF','FOR']:msg=msg[1:-1]
   if op.startswith('END'):depth-=1
   title={'REQUIRE':'输入　','ENSURE':'输出　','IF':'若　','FOR':'遍历　','ENDIF':'结束判断','ENDFOR':'结束循环','STATE':''}[op]
   if op not in ('REQUIRE','ENSURE'):num+=1
   out+='ALGXXX'+str(depth)+('　' if not num else str(num)+'　')+title+msg+'\n\n'
   if op in ['IF','FOR']:depth+=1
  return out
 t=re.search(r'\\bicaption\{(.*)\}\{(.*)\}\\label\{([^}]+)',s)
 title='表 '+labs[t[3]]+'　'+t[1];tables.append(title)
 note=s.split('footnotesize ')[-1].split(r'\end{minipage}')[0] if 'footnotesize ' in s else ''
 return cap(title)+cap('Tab. '+labs[t[3]]+'　'+t[2])+tab(s)+('NOTXXX'+note+'\n\n' if note else '')
def fig(m):
 s=m[0];t=re.search(r'\\bicaption\{(.*)\}\{(.*)\}\\label\{([^}]+)',s)
 fn=re.search(r'figures/([\w_]+).pdf',s)[1];title='图 '+labs[t[3]]+'　'+t[1];figs.append(title)
 return '\n\n'+r'\includegraphics[width=5.4in]{build/fig/'+fn+'.png}\n\n'+cap(title)+cap('Fig. '+labs[t[3]]+'　'+t[2])
def ch(fn,n):
 s=read(fn+'.tex');a=0;b=0;o=[];eq=0
 for line in s.splitlines():
  if line.startswith(r'\ifdefined\ustbUseSchoolFonts'):continue
  m=re.match(r'\\(chapter|section|subsection)(?:\[.*\])?\{(.+?)\}(?:\\label.*)?$',line)
  if m:
   name=m[2].replace('\\\\','')
   if m[1]=='chapter':
    t=('附录 ' if n in 'AB' else '')+n+'　'+name;line=h(t);toc.append(t)
   elif m[1]=='section':
    a+=1;b=0;t=f'{n}.{a}　{name}';line=r'\subsection{'+t+'}';toc.append(t)
   else:
    b+=1;line=r'\subsubsection{'+f'{n}.{a}.{b}　{name}'+'}'
  if r'\begin{equation}' in line:eq+=1
  line=line.replace(r'\end{equation}',r'\end{equation}'+'\n\nEQNXXX'+n+'-'+str(eq)+'\n\n')
  o.append(line)
 s=re.sub(r'\\input\{([^}]+)\}',inc,'\n'.join(o))
 s=re.sub(r'\\begin\{figure\}.*?\\end\{figure\}',fig,s,flags=re.S)
 return sub(s).replace(r'\begin{equation}', '\n\n\\[').replace(r'\end{equation}', '\\]\n\n')

import json,shutil,copy
use_source_han=json.loads(read('build/font-list.json')).get('sourcehan',False)
SONG,HEI=('Source Han Serif SC','Source Han Sans SC') if use_source_han else ('宋体','黑体')
from docx.enum.text import WD_TAB_ALIGNMENT as T,WD_TAB_LEADER as Lead
from docx.enum.section import WD_SECTION_START as Start
from docx.enum.style import WD_STYLE_TYPE
from docx.text.paragraph import Paragraph
from docx.table import Table
blind='blind' in sys.argv
name='thesis_revision5'+('_blind' if blind else '')
work=P('tmp')/name;work.mkdir(parents=True,exist_ok=True)
pagefile=work/'pages.json';pages=json.loads(pagefile.read_text()) if pagefile.exists() else {}
main='\n\n'.join(ch('chapters/chapter'+n,n) for n in '123456')
back=ch('appendix/reproducibility','A')+ch('appendix/extra_results','B')
front=''
for lang,t,k in [('Chinese','摘　要','关键词：'),('English','ABSTRACT','Key Words: ')]:
 s=read('frontmatter/abstracts.tex').split(r'\begin{'+lang+'Abstract}')[1].split(r'\end{'+lang+'Abstract}')[0];front+=h(t)+re.sub(r'\\\w+Keywords\{(.*)\}',lambda m:'\n\n'+k+m[1],s)
syms=read('frontmatter/symbols.tex').split(r'\chapter*{')[1:]
endheads=['致谢','作者简历及在学研究成果','独创性说明','关于论文使用授权的说明','学位论文数据集']
for title,lines in [('目　录',['摘　要','ABSTRACT','插图清单','附表清单']+[x.split('}')[0] for x in syms]+[x for x in toc if not re.match('^[AB][.]|^附录',x)]+['参考文献']+[x for x in toc if x.startswith('附录') or x.startswith(('A.','B.'))]+endheads),('插图清单',figs),('附表清单',tables)]:front+=h(title)+'\n\n'.join('IDXYYY'+x for x in lines)
for x in syms:front+=h(x.split('}')[0])+tab(x)
refs=h('参考文献')
for n,x in enumerate(re.findall(r'\\bibitem\{.*?\}\s*(.+)',read('references.tex')),1):
 x=re.sub(r'\\mbox\{\\href\{[^}]+\}\{DOI: \\nolinkurl\{(.*?)\}\}\}',r'DOI: \1',x)
 x=re.sub(r'\\href\{([^}]+)\}\{([^}]+)\}',r'\2 \\url{\1}',x)
 refs+=f'REFXXX[{n}] '+x+'\n\n'
cls=read('ustbthesis.cls')
tail=h('致谢')+h(endheads[1])+('姓名：[本论文作者]\n\n学号：[论文作者学号]\n\n导师：[本论文导师]' if blind else '姓名：　　　　　　　　　学号：\n\n教育经历\n\n在学研究成果')
for k,t in [('独创性说明','本人声明'),('关于论文使用授权的说明','本人完全')]:
 tail+=h(k)+next(v for v in cls.splitlines() if v.startswith(t))
 if t=='本人完全':tail+='\n\n（保密的论文在解密后应遵循此规定）'
 tail+='\n\nSIGXXX'+('作者签名：　　　　　　　　日期：　　　年　　月　　日' if t=='本人声明' else '签名：　　　　　导师签名：　　　　　日期：　　　　　　')
tail+=h('学位论文数据集')
s=front+'\n\n'+main+'\n\n'+refs+'\n\n'+back+'\n\n'+tail
s=re.sub(r'(?<=[\u3400-\u9fff，、])\n(?=[\u3400-\u9fff])','',s)
s=re.sub(r'\\rm ([a-z]+)',lambda m:r'\mathrm{'+m[1]+'}',s)
(work/'word.tex').write_text(s)
sp.run(['pandoc','-f','latex','-t','docx','--wrap=none','-o',str(work/'word.docx'),str(work/'word.tex')],check=True)
d=Document(work/'word.docx')
def node(t,**kwargs):
 a=OxmlElement('w:'+t)
 for k,v in kwargs.items():a.set(qn('w:'+k),str(v))
 return a
def font(o,sz,bold=False,role='text'):
 o.font.name='Times New Roman';o.font.size=Pt(sz);o.font.bold=bold;o.font.color.rgb=RGBColor(0,0,0)
 ft=o._element.get_or_add_rPr().rFonts
 for k in list(ft.attrib):
  if 'theme' in k.lower():del ft.attrib[k]
 ft.set(qn('w:eastAsia'),HEI if role in ('heading','caption') else SONG)
def setp(p,sz,b=False,align=0,line=1.30,bef=0,aft=0,indent=0):
 p.alignment=align;u=p.paragraph_format;u.line_spacing=line;u.space_before=Pt(bef);u.space_after=Pt(aft);u.first_line_indent=Pt(indent);u.widow_control=True
 role='heading' if p.style.name.startswith('Heading') else 'caption' if p.style.name=='Caption' else 'text'
 for r in p.runs:font(r,sz,b,role)
 if indent==24:
  p._p.get_or_add_pPr().find(qn('w:ind')).set(qn('w:firstLineChars'),'200')
  p._p.get_or_add_pPr().find(qn('w:spacing')).attrib.update({qn('w:beforeLines'):'10',qn('w:afterLines'):'10'})
def field(p,command,val,size=10.5,bold=False):
 p.add_run()._r.append(node('fldChar',fldCharType='begin'))
 x=node('instrText');x.set(qn('xml:space'),'preserve');x.text=' '+command+' ';p.add_run()._r.append(x)
 p.add_run()._r.append(node('fldChar',fldCharType='separate'))
 font(p.add_run(val),size,bold)
 p.add_run()._r.append(node('fldChar',fldCharType='end'))
def clean(p,k):
 for r in p.runs:
  if not k:break
  l=min(len(k),len(r.text))
  if l:r.text=r.text[l:]
  k=k[l:]
def par(before):
 p=node('p');before.addprevious(p);return Paragraph(p,d)
for n in ['Normal','Body Text','First Paragraph','Compact','Heading 1','Heading 2','Heading 3','Caption','Image Caption','Table Caption']:
 if n not in d.styles:d.styles.add_style(n,WD_STYLE_TYPE.PARAGRAPH)
 sty=d.styles[n];font(sty,{'Heading 1':15,'Heading 2':14,'Heading 3':14}.get(n,12),n.startswith('Heading'),'heading' if n.startswith('Heading') else 'caption' if 'Caption' in n else 'text')
 if n.startswith('Heading'):
  pf=sty.paragraph_format;pf.space_before=pf.space_after=Pt(17 if n=='Heading 1' else 13);pf.line_spacing=1.30
  sty.font.italic=False
  for r in sty.element.xpath('.//w:spacing'):
   for attr in ['beforeLines','afterLines','beforeAutospacing','afterAutospacing']:r.attrib.pop(qn('w:'+attr),None)
 if n.startswith('Heading'):
  for el in sty.element.xpath('.//w:bottom|.//w:numPr'):el.getparent().remove(el)
  sty.paragraph_format.keep_with_next=True
def setsection(sec):
 sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.left_margin=Cm(3);sec.right_margin=Cm(3);sec.top_margin=Cm(3);sec.bottom_margin=Cm(2);sec.gutter=Cm(1)
 sec.header_distance=Cm(1.5);sec.footer_distance=Cm(1.5)
 for x in sec._sectPr.xpath('w:docGrid|w:pgNumType|w:titlePg'):sec._sectPr.remove(x)
setsection(d.sections[0])
d.settings.odd_and_even_pages_header_footer=True
d.settings.element.append(node('mirrorMargins'))
if 'Hyperlink' in d.styles:
 hy=d.styles['Hyperlink'];font(hy,10.5);hy.font.underline=False
sc=d.sections[0]
for hd,t in [(sc.header,'北京科技大学硕士学位论文'),(sc.even_page_header,'材料逆向生成研究')]:
 p=hd.paragraphs[0];p.add_run(t);setp(p,10.5,False,1,1)
 lines=node('pBdr');lines.append(node('bottom',val='single',sz=5,color='000000',space=3));p._p.get_or_add_pPr().append(lines)
for ft in [sc.footer,sc.even_page_footer]:
 p=ft.paragraphs[0];p.alignment=1;field(p,'PAGE','1')
secbase=copy.deepcopy(sc._sectPr)
def endsec(before,kind):
 s=copy.deepcopy(secbase)
 if kind=='cover':
  for v in s.xpath('w:headerReference|w:footerReference'):s.remove(v)
 if kind=='roman':s.append(node('pgNumType',fmt='upperRoman',start=1))
 if kind=='first':s.append(node('pgNumType',fmt='decimal',start=1))
 if kind=='more':s.append(node('pgNumType',fmt='decimal'))
 if kind=='roman2':s.append(node('pgNumType',fmt='upperRoman'))
 s.append(node('type',val='oddPage'))
 u=par(before);setp(u,1,False,0,1);u.paragraph_format.line_spacing=Pt(1)
 u._p.get_or_add_pPr().append(s)
sc._sectPr.append(node('type',val='oddPage'));sc._sectPr.append(node('pgNumType',fmt='decimal'))
def coverline(t,sz=14,b=False,align=1,bef=0):
 p=par(first._p)
 if '：' in t and t.split('：')[-1].endswith('　') and len(t.split('：'))==2:
  a0,b0=t.split('：');p.add_run(a0+'：');p.add_run(b0).underline=True
 else:p.add_run(t)
 setp(p,sz,b,align,1.3,bef);return p
first=d.paragraphs[0]
major=re.search(r'\\Major\{(.*?)\}',read('frontmatter/identity.tex'))[1]
# The binding margin is counted in addition to the four physical margins.
from lxml import etree
from docx.oxml import parse_xml
secure=parse_xml(P('scripts/security.xml').read_bytes())
for obj in secure.iter(qn('w:txbxContent')):
 if not any((v.text or '').strip() for v in obj.iter(qn('w:t'))):
  p0=obj.find(qn('w:p'))
  for child in list(p0):p0.remove(child)
  rr=node('r');rp=node('rPr')
  for z in [node('rFonts',ascii='Times New Roman',hAnsi='Times New Roman',eastAsia=SONG),node('sz',val='21'),node('u',val='single')]:rp.append(z)
  rr.append(rp);tx=node('t');tx.text='\u00a0'*23
  rr.append(tx);p0.append(rr)
for obj in secure.iter(qn('w:txbxContent')):
 for r in obj.iter(qn('w:r')):
  rp=r.find(qn('w:rPr'))
  if rp is not None:
   z=rp.find(qn('w:sz'))
   if z is None:z=node('sz');rp.append(z)
   z.set(qn('w:val'),'21')
first._p.addprevious(secure)
coverline('论文题目：  材料逆向生成研究',18,True,1,185)
for j,label in enumerate(['学　　　号','研　究　生','专 业 名 称']):
 p=par(first._p)
 p.add_run(label+'：')
 p.add_run('\u00a0'*19+(major if j==2 else '')+'\u00a0'*12).underline=True
 setp(p,15,False,0,1.30,153 if not j else 9)
 p.paragraph_format.left_indent=Cm(2.22)
coverline('　　　　年　　　月　　　日',15,False,1,74)
if not blind:
 for t,sz,b,align,gap in [
 ('材料逆向生成研究',18,True,1,40),('Research on Inverse Materials Generation',17,True,1,50),('研究生：　　　　　　　　　',13,False,1,70),('指导教师：　　　　　　　　',13,False,1,14),('北京科技大学　　　　　　　',13,False,1,26),('北京 100083，中国',13,False,1,8),('Master Degree Candidate:                                  ',13,False,1,60),('Supervisor:                                                    ',13,False,1,10),('University of Science and Technology Beijing',13,False,1,24),('30 Xueyuan Road, Haidian District',13,False,1,5),('Beijing 100083, P.R. China',13,False,1,5),
 ('中图分类号：　　　　　　学校代码：10008',13,False,0,21),('U D C：　　　　　　　　 密　　级：',13,False,0,12),('北京科技大学硕士学位论文',18,True,1,79),('论文题目：　材料逆向生成研究',15,True,0,60),('研 究 生：　　　　　　　　　',14,False,0,40),('指导教师：　　　　　单位：　　　　　职称：',13,False,0,32),('指导小组成员：　　　单位：　　　　　职称：',13,False,0,18),('　　　　　　　　　　单位：　　　　　职称：',13,False,0,18),('论文提交日期：　　　　年　　 月　　 日',13,False,0,34),('学位授予单位：　北京科技大学',14,False,0,19)]:
  if t in ['材料逆向生成研究','中图分类号：　　　　　　学校代码：10008']:endsec(first._p,'cover')
  coverline(t,sz,b,align,gap)
endsec(first._p,'cover')


def key(t):return re.sub('[^a-zA-Z0-9\u4e00-\u9fff]','',t)
book=[];idx=[];eqs=[];ends=False;cur='roman';a=d.paragraphs
start=next(i for i,p in enumerate(a) if p._p is first._p)
for i in range(start,len(a)):
 p=a[i];t=p.text;l=p.style.name
 if l=='Heading 1':
  if i>start:
   endsec(p._p,cur)
   cur='first' if t.startswith('1　') else ('more' if cur in ('first','more') else 'roman2')
  if t=='ABSTRACT':
   x=par(p._p);x.add_run('Research on Inverse Materials Generation');setp(x,15,True,1,1.15,5,4);x.paragraph_format.keep_with_next=True
  setp(p,15,True,1,2.41 if t.startswith('附录') else 1.3,17 if cur in ('first','more') else 5,16.5 if t.startswith('附录') else 17)
  book.append((t,p));p.paragraph_format.keep_with_next=t!='致谢'
 elif l.startswith('Heading'):
  setp(p,14,True,0,1.3,13,13)
  if l=='Heading 2':book.append((t,p))
 elif t.startswith('IDXYYY'):
  idx.append((t[6:],p))
 elif t.startswith('EQNXXX'):
  eqs.append((a[i-1],p,t[6:]));assert a[i-1]._p.xpath('m:oMathPara'),(i,t)
 elif t.startswith('CAPXXX'):
  t=t[6:];clean(p,'CAPXXX');p.style='Caption'
  m=re.match(r'^(图|表|算法) (\d+)-(\d+)(.*)$',t)
  if m:
   p.clear();p.add_run(m[1]+' '+m[2]+'-')
   field(p,'SEQ '+m[1]+(r' \r 1' if m[3]=='1' else ''),m[3])
   p.add_run(m[4]);book.append((t,p))
  setp(p,10.5 if m else 10,True if m else False,1,1.12,4 if m else 0,1 if m else 5)
  p.paragraph_format.keep_with_next=not t.startswith('Fig.')
  for r in p.runs:r.italic=False
 elif t.startswith('ALGXXX'):
  clean(p,t[:7]);setp(p,10.5,False,0,1.12,1,1);p.paragraph_format.left_indent=Cm(.5+.45*int(t[6]))
  p.paragraph_format.keep_with_next=a[i+1].text.startswith('ALGXXX')
 elif t.startswith('REFXXX'):
  clean(p,'REFXXX');setp(p,10.5,False,3,1.15,1,3,-21);p.paragraph_format.left_indent=Pt(21);p.paragraph_format.keep_together=True
 elif t.startswith('NOTXXX'):
  clean(p,'NOTXXX');setp(p,10,False,3,1.18,2,5)
 elif t.startswith('SIGXXX'):
  clean(p,'SIGXXX');setp(p,12,False,2,1.30,44)
  if '导师签名' in p.text:
   p.clear();font(p.add_run('签名：___________　导师签名：___________　日期：____________'),12)
 elif p._p.xpath('.//w:drawing'):
  setp(p,10,False,1,1.0,6,0);p.paragraph_format.keep_with_next=True
 elif p._p.xpath('m:oMathPara'):setp(p,12,False,1,1.0,2,2)
 elif t.startswith(('关键词：','Key Words:')):
  setp(p,12,False,0,1.2,8,0)
  if len(p.runs)==1:
   p.clear();n=4 if t.startswith('关键词') else 10;font(p.add_run(t[:n]),12,True);font(p.add_run(t[n:]),12)
 elif cur=='roman2' and i<start+12:setp(p,12,False,3,1.22,1,2,24)
 elif t.startswith(('姓名：','导师：','学号：','教育经历','在学研究')):setp(p,12,False,0,1.3,8,4)
 else:setp(p,12,False,3,1.30,1.5,1.5,24)
for ix,p in enumerate(a):
 if p.style.name=='Heading 2' and p.text.startswith('3.6　'):
  a[ix-1].paragraph_format.keep_together=True
  a[ix-1].paragraph_format.keep_with_next=True
  a[ix+1].paragraph_format.keep_together=True
bm={}
for j,(t,p) in enumerate(book):
 n='r5_'+str(j+1);bm[key(t)]=n
 p._p.insert(1,node('bookmarkStart',id=j+200,name=n));p._p.append(node('bookmarkEnd',id=j+200))
for t,p in idx:
 n=bm[key(t)];p.clear();subhd=bool(re.match('[1-6AB][.]',t));captn=t.startswith(('图 ','表 '))
 p.add_run(t);p.add_run('\t');field(p,'PAGEREF '+n+r' \h'+(r' \* ROMAN' if int(n.split('_')[1])<8 else ''),str(pages.get(n,'1')))
 # The SC OpenType metrics otherwise put the last TOC row on a page by itself.
 gap=0 if use_source_han and not captn else 1
 setp(p,10.5 if captn else 11,not subhd and not captn,0,1.13 if captn else 1.2,gap,gap)
 if subhd:p.paragraph_format.left_indent=Cm(.65)
 p.paragraph_format.tab_stops.add_tab_stop(Cm(13.88),T.RIGHT,Lead.DOTS)
(work/'marks.json').write_text(json.dumps({bm[key(t)]:t for t,p in idx},ensure_ascii=False,indent=1))
for i,tb in enumerate(d.tables):
 tb.alignment=TA.CENTER;tb.autofit=False
 nc=len(tb.columns);nr=len(tb.rows)
 cols=[[len(c.text)+sum('\u3400'<=v<='\u9fff' for v in c.text) for c in col.cells] for col in tb.columns]
 ws=[max(5,max(a))**.86 for a in cols];widths=[14*v/sum(ws) for v in ws]
 if i in [0,1]:widths=[4.1,9.9]
 if tb.cell(0,0).text=='信息' and nc==4:widths=[2.4,4.2,3.95,3.45]
 if i==15:widths=[3.5,3.05,7.45]
 for col,z in zip(tb.columns,widths):col.width=Cm(z)
 for j,row in enumerate(tb.rows):
  rr=row._tr.get_or_add_trPr();rr.append(node('cantSplit'))
  if j==0:rr.append(node('tblHeader'))
  for k,cell in enumerate(row.cells):
   cell.width=Cm(widths[k]);cell.vertical_alignment=VA.CENTER
   bord=node('tcBorders')
   for side in ['top','bottom','left','right']:
    weight=10 if (side=='top' and j==0) or (side=='bottom' and j==nr-1) else 5 if side=='bottom' and j==0 else 0
    bord.append(node(side,val='single' if weight else 'nil',sz=weight,color='202020'))
   cell._tc.get_or_add_tcPr().append(bord)
   for pp in cell.paragraphs:
    setp(pp,9 if nc>=6 else 10,j==0,0 if nc<=3 or k==0 else 1,1.10,2,2)
    pp.paragraph_format.keep_with_next=j<nr-1 and nr<23
for p,q,no in eqs:
 tb=d.add_table(1,2);tb.autofit=False;tb.alignment=TA.CENTER
 p._p.addprevious(tb._tbl);r=tb.rows[0];r._tr.get_or_add_trPr().append(node('cantSplit'))
 for j,sz in enumerate([12.45,1.55]):
  cell=r.cells[j];tb.columns[j].width=cell.width=Cm(sz);cell.vertical_alignment=VA.CENTER
  if j==0:cell._tc.replace(cell.paragraphs[0]._p,p._p)
  else:
   z=cell.paragraphs[0];z.text='('+no+')';setp(z,11,False,2,1,0,0)
 q._p.getparent().remove(q._p)
reg=json.loads(read('scripts/register.json'));reg[3][-1][0]='硕士';reg[5]=[['材料逆向生成研究',2],['Research on Inverse Materials Generation',2],['中文',1]]
reg[6]=[['作者姓名*　'+('[本论文作者]' if blind else ''),3],['学号*　'+('[论文作者学号]' if blind else ''),2]]
reg[12]=[['导师姓名*　'+('[本论文导师]' if blind else ''),3],['职称*',2]]
tb=d.add_table(len(reg),5);tb.alignment=TA.CENTER;tb.autofit=False
for col in tb.columns:col.width=Cm(2.8)
bds=node('tblBorders')
for side in ['top','bottom','left','right','insideH','insideV']:bds.append(node(side,val='single',sz=5,color='000000'))
tb._tbl.tblPr.append(bds)
for i,row in enumerate(reg):
 k=0
 for v,count in row:
  c=tb.cell(i,k)
  if count>1:c=c.merge(tb.cell(i,k+count-1))
  c.width=Cm(2.8*count);c.vertical_alignment=VA.CENTER;c.text=v;setp(c.paragraphs[0],10,False,0,1.04,2,2);k+=count

if 'fields' not in sys.argv:
 # Make the main contents field refreshable in Word. Captions use independent SEQ fields.
 pp=next(p for p in d.paragraphs if p.text=='目　录')
 pp.style='Normal';setp(pp,15,True,1,1.3,5,14)
 for ty in ['c','图','表']:
  group=[p for t,p in idx if ('图' if t.startswith('图 ') else '表' if t.startswith('表 ') else 'c')==ty]
  p,q=group[0],group[-1];before=p.runs[0]._r
  command=r'TOC \o "1-2" \h \z' if ty=='c' else 'TOC \\h \\z \\c "'+ty+'"'
  x=node('instrText');x.set(qn('xml:space'),'preserve');x.text=' '+command+' '
  for u in (node('fldChar',fldCharType='begin'),x,node('fldChar',fldCharType='separate')):
   r=node('r');r.append(u);before.addprevious(r)
  q.add_run()._r.append(node('fldChar',fldCharType='end'))
 
 
# Explicit non-theme faces for Latin and East Asian text. Keep OMML equation fonts.
for root in [d.styles.element,d._element]:
 for el in root.iter(qn('w:rFonts')):
  if any(e.tag in [qn('m:oMath'),qn('m:oMathPara')] for e in el.iterancestors()):continue
  for k in list(el.attrib):
   if 'theme' in k.lower():del el.attrib[k]
  for k in ['ascii','hAnsi','cs']:el.set(qn('w:'+k),'Times New Roman')
  if el.get(qn('w:eastAsia')) not in (SONG,HEI):el.set(qn('w:eastAsia'),SONG)
for el in d.settings.element.iter(qn('m:mathFont')):el.set(qn('m:val'),'Cambria Math')
for pp in d.paragraphs:
 if pp.text=='目　录':
  for r in pp.runs:font(r,15,True,'heading')
d.core_properties.author='';d.core_properties.last_modified_by='';d.core_properties.title='材料逆向生成研究';d.core_properties.comments=''
d.save(name+'.docx');print(name, len(eqs), len(d.inline_shapes),len(d.tables), len(idx))

