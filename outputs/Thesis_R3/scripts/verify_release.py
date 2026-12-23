"""From the package root. Requires Python 3.10+ and pdftotext, no simulation or model."""
from pathlib import Path as P
import subprocess,zipfile,re,json,csv,collections,hashlib,statistics
from xml.etree import ElementTree as ET
def rows(n):return list(csv.DictReader(open(n,encoding='utf-8-sig')))
def r(n):return rows('results/'+n+'.csv')
def ck(t):return re.sub(r'\s+','',t)
pdf=subprocess.check_output(['pdftotext','-layout','thesis_revision3.pdf','-']).decode()
pg=pdf.split('\f')[:-1]
assert len(pg)==111 and len(r('pages_pdf'))==len(pg)
assert [i+1 for i,s in enumerate(pg) if not s.strip()]==[2,4,6,8,16,18,20,22,24,32,92,98,102,104,106,108,110]
assert '??' not in pdf and '�' not in pdf
z=zipfile.ZipFile('thesis_revision3.docx');assert z.testzip() is None
root=ET.fromstring(z.read('word/document.xml'))
ns={'m':'http://schemas.openxmlformats.org/officeDocument/2006/math','w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
word=''.join(w.text or '' for w in root.iter() if w.tag in {'{'+ns[n]+'}t' for n in ns})
assert not any(t in word for t in ['CAPXXX','REFXXX','IDXYYY','ALGXXX',r'\mathrm',r'\qquad'])
for e,count in [('m:oMathPara',41),('w:drawing',20),('w:tbl',30)]:
 assert len(root.findall('.//'+e,ns))==count
print('docx math',len(root.findall('.//m:oMath',ns)))
chapters=sorted(P('chapters').glob('*.tex'))
alltex='\n'.join(x.read_text() for x in chapters+list(P('tables').glob('*.tex'))+list(P('algorithms').glob('*.tex')))
titles=re.findall(r'\\section\{([^}]+)\}',alltex)
norm=lambda s:re.sub(r'[^\u3400-\u9fffA-Za-z0-9]','',s)
for title in titles:
 assert norm(title) in norm(pdf) and norm(title) in norm(word),title
assert not re.search(r'\b(?:C2|B3|I11|D4|P116|P406|W46|W47|STOP|GO|Batch1\d)\b|模拟盲审|护栏|放行门槛',alltex)
for marker in ('20.67','16.93','24.61','90.01','69.34','8.16','25.87','3.82','28.07','28.04','28.57','25.16','25.21','7.05','5.14','6.16','4.44','19.43','18.04','1.57','1.79','0.12135','0.12093','0.13156','17.37','70.50','52.92','52.60','4.95','26.55','3.14','2.60','42.685','63.790'):
 assert marker in ck(pdf) and marker in ck(word),marker
labels=set(re.findall(r'\\label\{((?:fig|tab|alg):[^}]+)',alltex));assert len(labels)==49 and labels.issubset(set(re.findall(r'\\ref\{([^}]+)',alltex)))
keys=list(dict.fromkeys(k for s in re.findall(r'\\cite\{([^}]+)\}',alltex) for k in s.split(',')))
assert len(keys)==43 and keys==re.findall(r'\\bibitem\{(\w+)\}',P('references.tex').read_text())==re.findall(r'@\w+\{(\w+),',P('references.bib').read_text())
print('PDF pages 111 (17 intentional duplex blanks), chapter sections',len(titles),'figure/table/algorithm references',len(labels),'citations',len(keys),'shared number checks 34')
a=r('ablation_requests');assert len(a)==1152 and len(set(v['request'] for v in a))==288
for k,ex in [('A00',(150,146,141)),('A10',(169,164,158)),('A01',(242,215,209)),('A11',(276,244,236))]:
 x=[q for q in a if q['arm']==k];assert len(x)==288 and len(set(i['target'] for i in x))==12
 assert (*[sum(int(q[col]) for q in x) for col in ['native','valid']],sum(int(q['unique']) for q in r('ablation_pool') if q['arm']==k))==ex
 print(k,ex)
targets=r('C2_target')
assert len(targets)==128 and sum(int(q['net']) for q in targets)==635 and sum(int(q['net'])>0 for q in targets)==106
for col,total in [('C0',2130),('C2',2765)]:assert sum(int(q[col]) for q in targets)==total
for row in r('conditional'):
 vals=collections.defaultdict(dict)
 for x in r('old_pools'):
  a=x[row['field']]
  if a:vals[(x['target'],x['seed'])][x['decode']]=float(a)
 pairs=[(k,v) for k,v in vals.items() if len(v)==2]
 assert len(pairs)==int(row['pairs'])
 for arm in ('C0','C2'):
  out=collections.defaultdict(list)
  for (target,seed),value in pairs:out[target].append(value[arm])
  assert abs(statistics.mean(statistics.mean(x) for x in out.values())-float(row[arm]))<1e-10
print('external generation and conditional subsets OK')
for protocol in ('hard','native'):
 u=[v for v in r('overlap') if v['protocol']==protocol]
 assert len(u)==58 and all(sum(a[k]=='True' for a in u)==51 for k in ['trajectory_exact','cif_bytes_exact'])
 num=1-sum(float(t['b3_seconds']) for t in u)/sum(float(t['serial_seconds']) for t in u)
 assert round(100*num,2)==(5.14 if protocol=='hard' else 7.05)
q=[x for x in r('fixed_identity') if x['arm']=='only2']
assert sum(int(v['perturb']) for v in q)==133456 and sum(int(v['fg']) for v in q)==3915 and not any(int(v['bad_f'])+int(v['bad_g']) for v in q)
q=[x for x in r('solver_identity') if x['arm']=='Q']
assert sum(int(v['agree']) for v in q)==sum(int(v['runs']) for v in q)==576
print('B3 full paired timing, Q perturbations and solver receipts OK')
v=r('Cross_391');u=[x for x in v if x['fit']=='False']
assert len(v)==391 and len(u)==93 and sum(x['same_cif']=='True' for x in v)==0
assert collections.Counter((a['forward'],a['reverse']).count('lattice') for a in u)=={2:77,1:4,0:12}
assert sum(x['combined']=='True' for x in u)==7 and len(r('Two_changes'))==2
assert len(rows('01_Revision_Tracking.csv'))==7
print('structure pairs and review counts OK')
print('PASS')
