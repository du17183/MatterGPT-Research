from pathlib import Path as P
import hashlib,csv,json,re,subprocess,zipfile,os
from xml.etree import ElementTree as E
def h(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def t(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
src=P('config/task.md').read_text()
names=set(re.findall(r'(?m)^(?:\d+\. )?(Thesis_\S+)$',src))-{'Thesis_SHA256SUMS'}
assert all(P(i).exists() for i in names)
print('All required named outputs except self-check manifest',len(names))
for p in list(P('.').glob('Thesis_*.md'))+[P('Thesis_Preparation_Overview.html')]:
 for u in re.findall(r'(?:\]\(|src="|href=")([^")]+)',p.read_text()):
  if not u.startswith('http') and u!='Thesis_SHA256SUMS':assert P(u).exists(),(p,u)
print('Local links checked')
for n,c in [('Thesis_03_B3_Chapter_Standalone.pdf',9),('Thesis_09_Supervisor_Report.pdf',4),('Thesis_02_C2_Mathematics.pdf',1),('raw/r2/thesis_revision2.pdf',81),('raw/r2/rebuilt.pdf',81)]:
 assert int(re.search(r'Pages:\s+(\d+)',subprocess.check_output(['pdfinfo',n]).decode())[1])==c
 print(n,c)
assert len(list(P('figures').glob('*.svg')))==len(list(P('figures').glob('*.pdf')))==19
for f in P('figures').glob('*.svg'):E.parse(f)
assert sum(z.startswith('### ') for z in P('Thesis_Defense_Questions_and_Answers.md').read_text().splitlines())==40
print('19 pairs of figures and 40 questions')
for name in ('Thesis_Supervisor_Report.docx','Thesis_Supervisor_Presentation.pptx'):
 with zipfile.ZipFile(name) as z:
  assert z.testzip() is None
  if name.endswith('pptx'):
   pp=[u for u in z.namelist() if re.fullmatch('ppt/slides/slide[0-9]+.xml',u)];assert len(pp)==12
   assert sum(z.read(f).count(b'<a:tbl>') for f in pp)==3
   assert len([u for u in z.namelist() if re.fullmatch('ppt/notesSlides/notesSlide[0-9]+.xml',u)])==12
   print('12 slides, 12 speaker notes, 3 native tables')
assert h('Thesis_Master_Evidence_Table.csv')==h('Thesis_07_Master_Evidence_Table.csv')
for row in t('Thesis_Master_Evidence_Table.csv'):
 for v in row['原始证据'].split('、'):assert P(v).is_file(),v
r=t('Thesis_01_Code_Data_Map.csv')
for u in r:
 p=P(os.environ['R'])/u['相对项目根路径']
 assert p.is_file() and h(p)==u['SHA256'],p
print('All mapped project files verified',len(r))
print('DELIVERABLES_PASS')
