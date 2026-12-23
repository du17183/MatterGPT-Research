"""Run in a clean clone with standard CPython 3.10+ and git, before creating any runtime output."""
import ast,csv,json,hashlib,subprocess,os,re
from urllib.parse import unquote
from pathlib import Path as P
os.chdir(P(__file__).resolve().parents[1])
def rows(path):return list(csv.DictReader(open(path,encoding='utf-8-sig')))
def git(*args):return subprocess.check_output(['git',*args]).decode()
tracked=set(git('ls-files','-z').strip('\0').split('\0'))
assert not any(s.startswith(('120000','160000')) for s in git('ls-files','--stage').splitlines())
assert not P('.gitmodules').exists()
manifest={}
for line in open('SHA256SUMS'):
 h,fn=line.rstrip('\n').split('  ',1)
 assert fn in tracked and fn not in manifest,fn
 manifest[fn]=h
assert set(manifest)|{'SHA256SUMS'}==tracked
sz=0
for s,h in manifest.items():
 p=P(s);b=p.read_bytes();sz+=len(b)
 assert len(b)<50*1024*1024 and hashlib.sha256(b).hexdigest()==h,s
 assert not b.startswith(b'version https://git-lfs.github.com/spec/v1'),s
 assert not set(p.parts)&{'.venv','.env','.ssh','__pycache__','node_modules'}
 assert p.suffix.lower() not in {'.docx','.pdf','.pem','.key','.ttf','.ttc','.otf','.bin','.so','.zip','.pt','.pth','.ckpt'}
print('SHA256 PASS',len(tracked),'tracked files',sz+P('SHA256SUMS').stat().st_size,'bytes incl manifest; no gitlinks, symlinks or LFS pointers')
a=rows('Source_Code_Coverage.csv')
for r in a:
 s=r['path'];assert manifest[s]==r['sha256'],s
 assert r['syntax']!='historic_issue',s
print('all listed implementations',len(a))
pr=rows('results/Batch01_11_220.csv')
assert len(pr)==220 and {r['id']for r in pr}=={'Batch%02d-I%02d'%(i,j)for i in range(1,12) for j in range(1,21)}
for r in pr:
 for k in ['config','report','experiment','source','train_entry','eval_entry']:assert r[k] in tracked,r[k]
 ci=json.load(open(r['config']))['id']; assert ci==r['config_id'] and ci[-3:]==r['id'][-3:]
 assert r['source'].endswith('/'+r['id'][-3:]+'/algorithm.py')
 assert ast.parse(P(r['source']).read_bytes()).body
 rec=json.load(open(r['experiment']))
 if '/correction/' in r['source']:
  assert r['id'] in ['Batch09-I17','Batch09-I18'] and ci[-3:] in rec and ci[-3:] in json.load(open(r['experiment'].replace('screening0','screening1')))
 else:assert any(isinstance(v,dict)and v.get('id','')==ci[-3:] for v in rec.values())
print('Batch01–11 PASS 220/220, including corrected Batch09 I17/I18')
r=rows('Experiment_Inventory.csv')
idx={t['id']for t in r}
for key,n in [('Q',10),('W',49),('Batch',16)]:
 assert all(key+'%02d'%i in idx for i in range(1,n+1))
assert all(t['status']=='NOT_RUN'for t in r if t['id']in {'Q02','Q03','Q04','Q05','Q06'})
for f in ['slices-inverse-generation/archive/project/experiments','work/innovation-research/experiments']:
 assert all(str(p)in {x['root']for x in r}for p in P(f).iterdir()if p.is_dir())
for x in r:
 for k in ['root','source','report','config','train_entry','eval_entry']:
  if x[k]:assert P(x[k]).exists(),x[k]
print('phase coverage PASS',len(r),'rows incl unrun plans')
q=P('outputs/Thesis_R5_Linux')
figs=list(csv.reader(open(q/'docs/Figures.csv',encoding='utf-8-sig')))[1:]
assert len(figs)==22
for row in figs:
 for i in (2,3):assert (q/row[i]).is_file(),row
for f in ['ScGePt.csv','example.json','example.cif','paired_trace.json','factorial.csv','cross.csv','summary.csv','system.csv']:
 assert (q/'figure_data'/f).exists(),f
print('22 R5 figures, sources and numeric inputs PASS')
def links(md):
 n=0
 for m in re.findall(r'\[[^\]\n]*\]\(([^)\n]+)\)',md.read_text()):
  if m.startswith(('http:','https:','#','mailto:')):continue
  p=md.parent/unquote(m.split('#')[0])
  assert p.exists() and p.resolve().is_relative_to(P.cwd()),(md,m)
  n+=1
 return n
print('relative links PASS',sum(links(f)for f in [P('README.md'),P('README_CN.md'),*P('docs').glob('*.md'),P('Repository_Restore_Guide.md')]))
print('PASS')
