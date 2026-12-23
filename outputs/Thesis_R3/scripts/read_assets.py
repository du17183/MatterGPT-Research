import os,hashlib,subprocess,json,csv,zipfile
from pathlib import Path as P
t,b,d,x,r=[P(os.environ[k]) for k in 'TBDXR']
f=[r/'outputs/innovation2-progress'/('Full_Progress_20261223.'+e) for e in ['html','md']]+[r/'outputs/Innovation2_Progress.csv',r/'outputs/rebuild_report/Final_Rebuild_Decision.md']
f+=list((r/'outputs/thesis-r2').glob('*'))+[z for z in (t/'raw/r2/manuscript').rglob('*') if z.is_file()]+list((t/'raw/r2/tools').glob('*'))
for q in [b,t,d]:
 for e in ['*.csv','*.md','*.tex','*.bib','*.pdf','src/*.py','results/*.csv','config/*']:f+=list(q.glob(e))
f+=list((d/'output/pdf').glob('*'))+list((d/'raw').glob('*'))
a=[]
for p in f:
 if not p.is_file():continue
 raw=p.read_bytes()
 if p.suffix=='.pdf':subprocess.run(['pdftotext',str(p),'tmp/'+p.stem+'.txt'],check=True)
 if p.suffix=='.zip':assert zipfile.ZipFile(p).testzip() is None
 a.append((str(p.relative_to(r)),len(raw),hashlib.sha256(raw).hexdigest()))
with open('results/Input_Audit.csv','w') as h:
 w=csv.writer(h);w.writerow(['relative','bytes','sha256']);w.writerows(a)
print(len(a))
