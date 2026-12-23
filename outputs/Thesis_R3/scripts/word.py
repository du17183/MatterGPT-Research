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
aux=read('build/tex/thesis_revision3.aux').replace('{}','')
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
 return cap(title)+cap('Tab. '+labs[t[3]]+'　'+t[2])+tab(s)
def fig(m):
 s=m[0];t=re.search(r'\\bicaption\{(.*)\}\{(.*)\}\\label\{([^}]+)',s)
 fn=re.search(r'figures/([\w_]+).pdf',s)[1];title='图 '+labs[t[3]]+'　'+t[1];figs.append(title)
 return '\n\n'+r'\includegraphics[width=5.65in]{build/fig/'+fn+'.png}\n\n'+cap(title)+cap('Fig. '+labs[t[3]]+'　'+t[2])
def ch(fn,n):
 s=read(fn+'.tex');a=0;b=0;o=[];eq=0
 for line in s.splitlines():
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
  line=line.replace(r'\end{equation}',r'\qquad\mathrm{('+n+'-'+str(eq)+r')}\end{equation}')
  o.append(line)
 s=re.sub(r'\\input\{([^}]+)\}',inc,'\n'.join(o))
 s=re.sub(r'\\begin\{figure\}.*?\\end\{figure\}',fig,s,flags=re.S)
 return sub(s).replace(r'\begin{equation}', '\n\n\\[').replace(r'\end{equation}', '\\]\n\n')
main='\n\n'.join(ch('chapters/chapter'+n,n) for n in '123456')
back=ch('appendix/reproducibility','A')+ch('appendix/extra_results','B')
front=h('北京科技大学硕士学位论文')+'TITXXX材料逆向生成研究\n\nTITXXXResearch on Inverse Materials Generation\n\n'+'\n\n'.join('METXXX'+x for x in ['作者　[待填]　　　　　学号　[待填]','专业名称　[待填]　　　研究方向　[待填]','指导教师　[待填]　　　学院　[待填]','中图分类号　[待填]　　UDC　[待填]','学校代码　10008　　　密级　[待填]','学位类别　[待填]　　　提交日期　[待填]','University of Science and Technology Beijing'])
for lang,t,k in [('Chinese','摘　要','关键词　'),('English','ABSTRACT','Keywords　')]:
 s=read('frontmatter/abstracts.tex').split(r'\begin{'+lang+'Abstract}')[1].split(r'\end{'+lang+'Abstract}')[0];front+=h(t)+re.sub(r'\\\w+Keywords\{(.*)\}',lambda m:'\n\n'+k+m[1],s)
for title,lines in [('目　录',toc[:toc.index(next(x for x in toc if x.startswith('附录 A')))]+['参考文献']+[x for x in toc if x.startswith('附录')]+['致谢','作者简历及在学研究成果','独创性声明','关于论文使用授权的说明','学位论文数据集']),('图目录',figs),('表目录',tables)]:
 front+=h(title)+'\n\n'.join('IDXYYY'+x for x in lines)
for x in read('frontmatter/symbols.tex').split(r'\chapter*{')[1:]:
 front+=h(x.split('}')[0])+tab(x)
refs=h('参考文献')
for n,x in enumerate(re.findall(r'\\bibitem\{.*?\}\s*(.+)',read('references.tex')),1):
 x=re.sub(r'\\mbox\{\\href\{[^}]+\}\{DOI: \\nolinkurl\{(.*?)\}\}\}',r'DOI: \1',x)
 x=re.sub(r'\\href\{[^}]*\}\{([^}]+)\}',r'\1',x)
 refs+=f'REFXXX[{n}] '+x+'\n\n'
last=read('thesis_revision3.tex').split(r'\chapter*{致谢}')[1]
tail=h('致谢')+last.split('致谢}\n')[1].split(r'\cleardoublepage')[0]+h('作者简历及在学研究成果')+'[作者信息及实际研究成果待本人填写]'
cls=read('ustbthesis.cls')
for k,starts in [('独创性声明','本人声明'),('关于论文使用授权的说明','本人完全')]:
 tail+=h(k)+'\n\n'.join(x for x in cls.split(r'\chapter*{'+k+'}')[1].split('\n}')[0].splitlines() if x.startswith((starts,'（保密','学校','学校有权','除','我','校','文。','交论文','采用影印')))
 if k.startswith('关于'):tail=tail.replace('送\n\n交论文','送交论文').replace('可以\n\n采用影印','可以采用影印')+'（保密的论文在解密后应遵循此规定）'
 tail+='\n\n作者签名　　　　　　　　　'+('导师签名　　　　　　　　' if k.startswith('关于') else '')+'日期　　　　　　　'
tail+=h('学位论文数据集')+r'''\begin{tabular}{ll}
项目 & 登记信息 \\
论文题名 & 材料逆向生成研究 \\
英文题名 & Research on Inverse Materials Generation \\
学校 & 北京科技大学（10008） \\
关键词 & 见中英文摘要 \\
语种 & 中文 \\
作者、学号、学院及学科 & 待填 \\
学制、类别与授予年月 & 待填 \\
导师、职称及评阅人 & 待填 \\
答辩委员会主席和成员 & 待填 \\
分类号、密级、资助和提交格式 & 待填 \\
\end{tabular}

'''+sub(last.split(r'\par\medskip')[1].split(r'\end{document}')[0])
s=front+'\n\n'+main+refs+back+tail
s=re.sub(r'\\rm ([a-z]+)',lambda m:r'\mathrm{'+m[1]+'}',s)
P('tmp/word.tex').write_text(s)
sp.run(['pandoc','-f','latex','-t','docx','--wrap=none','-o','tmp/word.docx','tmp/word.tex'],check=True)
d=Document('tmp/word.docx')
sec=d.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.left_margin=Cm(3.0);sec.right_margin=Cm(2.65);sec.top_margin=Cm(2.85);sec.bottom_margin=Cm(2.65)
def node(t,**kwargs):
 a=OxmlElement('w:'+t)
 for k,v in kwargs.items():a.set(qn('w:'+k),str(v))
 return a
def font(o,sz,bold=False):
 o.font.name='Liberation Serif';o.font.size=Pt(sz);o.font.bold=bold;o.font.color.rgb=RGBColor(0,0,0)
 o._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Noto Sans CJK SC' if bold else 'Noto Serif CJK SC')
for nm in ['Normal','Body Text','First Paragraph','Compact','Heading 1','Heading 2','Heading 3']:
 if nm in d.styles:font(d.styles[nm],12)
hd=sec.header.paragraphs[0];hd.alignment=1;font(hd.add_run('北京科技大学硕士学位论文'),10)
ft=sec.footer.paragraphs[0];ft.alignment=1;ft._p.append(node('fldSimple',instr='PAGE'));sec.different_first_page_header_footer=True
def clean(p,k):
 for r in p.runs:
  if not k:break
  l=min(len(k),len(r.text))
  if l:r.text=r.text[l:]
  k=k[l:]
def setp(p,sz,b=False,align=0,line=1.25,bef=0,aft=4,indent=0):
 p.alignment=align;u=p.paragraph_format;u.line_spacing=line;u.space_before=Pt(bef);u.space_after=Pt(aft);u.first_line_indent=Pt(indent);u.widow_control=True
 for r in p.runs:font(r,sz,b)
counts=collections.Counter()
for i,p in enumerate(d.paragraphs):
 t=p.text;nm=p.style.name;u=p.paragraph_format;typ=t[:6];counts[typ if typ in ['IDXYYY','CAPXXX','METXXX','TITXXX','REFXXX','ALGXXX'] else nm]+=1
 if nm.startswith('Heading'):
  if t.startswith("4　面向晶体"):p.text=t.replace("求值与有限","求值\n与有限")
  l=int(nm[-1]);setp(p,[0,17,14,12][l],True,int(l==1),1.28,10,12);u.keep_with_next=True;u.page_break_before=l==1 and i>0
 elif typ in ('CAPXXX','IDXYYY','METXXX','TITXXX','REFXXX','ALGXXX'):
  clean(p,typ)
  if typ=='CAPXXX':
   setp(p,10.3,False,1,1.1,3,3);u.keep_with_next=not p.text.startswith('Fig.');u.keep_together=True
  if typ=='IDXYYY':
   b=bool(re.match('^[1-6]　',p.text));setp(p,10.5,b,0,1.05,2 if b else 0,1);u.keep_with_next=b
  if typ in ('METXXX','TITXXX'):setp(p,14 if typ=='METXXX' else 19,typ=='TITXXX',1,1.45,20,10)
  if typ=='REFXXX':setp(p,10.5,False,0,1.2,0,6,-19);u.left_indent=Pt(19);u.keep_together=True
  if typ=='ALGXXX':
   k=int(p.text[0]);clean(p,str(k));setp(p,10.5,False,0,1.17,0,2);u.left_indent=Pt(k*15+5);u.keep_with_next='结束循环' not in t and '记录' not in t
 elif p._p.xpath('.//w:drawing'):p.alignment=1;u.keep_with_next=True
 elif p._p.xpath('.//m:oMathPara'):setp(p,11,False,1,1.2,4,4)
 else:setp(p,11.5 if i<18 else 12,False,3,1.2 if i<18 else 1.33,0,4,24 if not t.startswith(('关键词','Keywords')) else 0)
for i,tb in enumerate(d.tables):
 tb.alignment=TA.CENTER;tb.autofit=False
 nc=len(tb.columns);nr=len(tb.rows)
 cols=[[len(c.text)+sum('\u3400'<=v<='\u9fff' for v in c.text) for c in col.cells] for col in tb.columns]
 ws=[max(4,max(a))**.86 for a in cols];widths=[15.15*v/sum(ws) for v in ws]
 if i in [0,1]:widths=[4.6,10.55]
 if nc==2 and i==len(d.tables)-1:widths=[6.25,8.9]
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
    setp(pp,9 if nc>=6 else 10,j==0,0 if nc<=3 or k==0 else 1,1.14,3,3)
    pp.paragraph_format.keep_with_next=j<nr-1 and nr<14
d.core_properties.author='';d.core_properties.title='材料逆向生成研究';d.core_properties.comments=''
d.save('thesis_revision3.docx')
print(len(d.tables),len(d.inline_shapes),counts)
print('math',len(d.element.xpath('.//m:oMath')),len(d.element.xpath('.//m:oMathPara')))
