import re,hashlib,csv,subprocess as sp,os,collections
from pathlib import Path as P
from PIL import Image,ImageChops,ImageOps,ImageDraw
def digest(t):return hashlib.sha256(t).hexdigest()
def save(n,rows):
 with open('results/'+n+'.csv','w') as h:
  c=csv.writer(h);c.writerows(rows)
src=P('build/r2/manuscript');a=[['file','bytes','sha256','sections','equations','labels','figures','tables','provisional','title']]
s='';lines=[['file','line','text']]
for p in sorted(src.rglob('*')):
 if not p.is_file():continue
 b=p.read_bytes();t=b.decode() if p.suffix in ('.tex','.bib','.cls') else ''
 if p.suffix=='.tex':
  s+=t+'\n';lines.extend((str(p.relative_to(src)),i,x) for i,x in enumerate(t.splitlines(),1) if x.strip())
 a.append([str(p.relative_to(src)),len(b),digest(b),*[t.count('\\'+v) for v in ['section{','begin{equation','label{','includegraphics','begin{table']],t.count('待填'),' / '.join(re.findall(r'\\(?:chapter|section)\*?\{(.+?)\}',t))])
save('R2_source',a);save('R2_line_index',lines)
aux=P('logs/tex/typeset.aux').read_text()
labels=re.findall(r'\\newlabel\{(.+?)\}\{\{([^}]*)\}',aux)
save('R2_labels',[['label','number']]+labels)
bib=set(re.findall(r'\\bibitem(?:\[.*?\])?\{(.*?)\}',s));cit=set(k for cs in re.findall(r'\\cite\w*\{([^}]+)\}',s) for k in cs.split(','))
bb=set(re.findall(r'@\w+\{([^,]+),',(src/'references.bib').read_text()))
print('sources',len(a)-1,'lines',len(lines)-1,'equations',s.count('\\begin{equation'),'figs',s.count('\\includegraphics'),'tables',s.count('\\begin{table'),'bib,cited,db',len(bib),len(cit),len(bb),'missing',cit-bib,bib^bb,'duplabels',[x for x,n in collections.Counter(x[0] for x in labels).items() if n>1])
eq=[k for k,v in labels if k.startswith('eq:')];print('eq keys',len(eq),'undefined',set(re.findall(r'\\(?:eq)?ref\{(.*?)\}',s))-set(u for u,v in labels))
pdf=[next((P(os.environ['R'])/'outputs/thesis-r2').glob('*.pdf')),next(P('build/r2/pdf').glob('*.pdf'))]
txt=[sp.check_output(['pdftotext','-layout',p,'-']).decode().split('\f')[:81] for p in pdf]
b=[['page','chars','same_text','orig_pix_sha256','rebuild_pix_sha256','pixel_diff_bbox','content_bbox','excerpt']]
thumb=Image.new('RGB',(1350,9*216),'#ccd6da')
for i in range(81):
 imgs=[]
 for j,p in enumerate(pdf):
  dest='build/view'+str(j);sp.run(['pdftoppm','-scale-to','1030','-gray','-f',str(i+1),'-l',str(i+1),'-singlefile',p,dest],check=True)
  imgs.append(Image.open(dest+'.pgm').copy())
 a1,a2=imgs;d=ImageChops.difference(a1,a2);t=txt[0][i]
 b.append([i+1,len(t),t==txt[1][i],*[digest(a.tobytes()) for a in imgs],d.getbbox(),ImageOps.invert(a1).getbbox(),' '.join(t.split())[:110]])
 a1.thumbnail((147,213));thumb.paste(a1,(150*(i%9),216*(i//9)))
save('R2_pdf_pages',b);thumb.save('results/R2_contact.png')
print('text same',sum(z[2] for z in b[1:]),'image same',sum(z[3]==z[4] for z in b[1:]),'blank',[z[0] for z in b[1:] if not z[6]])
