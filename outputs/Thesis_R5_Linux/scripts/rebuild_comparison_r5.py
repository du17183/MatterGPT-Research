"""Compare two fresh R5 builds. Run after build_all.sh sourcehan in both directories."""
import subprocess as sp, zipfile,hashlib,sys,re,unicodedata
from pathlib import Path as P
dst=P(sys.argv[1])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pg(f,mode):return [re.sub(r'\s+','',unicodedata.normalize('NFC',p)) for p in sp.check_output(['pdftotext',mode,str(f),'-']).decode().split('\f')[:-1]]
for sn,t,tw in [('thesis_revision5','pdf','wd'),('thesis_revision5_blind','bl','wb')]:
 for where,tag in [('.',t),('tmp',tw)]:
  f=P(where,sn+'.pdf')
  for opt in ['-layout','-raw']:
   a=pg(f,opt);b=pg(dst/f,opt)
   assert len(a)==len(b)
   diff=[i+1 for i,(x,y) in enumerate(zip(a,b)) if x!=y]
   print(f,opt,'page count',len(a),'different text after removing whitespace',diff)
  images=sorted(P('tmp',tag).glob('p-*.png'))
  assert len(images)==len(a)
  print(f,'550px matching raster files',sum(sha(x)==sha(dst/x) for x in images),'/',len(images))
 with zipfile.ZipFile(sn+'.docx') as a,zipfile.ZipFile(dst/(sn+'.docx')) as b:
  k=sorted(set(a.namelist())|set(b.namelist()))
  print(sn,'DOCX differing parts',[x for x in k if x not in a.namelist() or x not in b.namelist() or a.read(x)!=b.read(x)][:12])
for folder,pattern in [('build/fig','*.png'),('build','draw_fonts_*.json')]:
 images=list(P(folder).glob(pattern));assert len(images)==22
 print(folder,pattern,'matching files',sum(sha(x)==sha(dst/x) for x in images),'/',len(images))

