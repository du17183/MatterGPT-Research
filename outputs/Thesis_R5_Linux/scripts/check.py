"""R5 release checks. No ML dependency. Install poppler-utils; run from the release root."""
from pathlib import Path as P
import csv,zipfile,re,hashlib,json,subprocess,os
from xml.etree import ElementTree as ET
def rows(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
def norm(s):return re.sub(r'\s+','',s)
def alnum(s):return re.sub(r'[^A-Za-z0-9\u3400-\u9fff]','',s)
def sha(f):return hashlib.sha256(P(f).read_bytes()).hexdigest()
def rendered(f):
 return subprocess.check_output(['pdftotext','-layout',f,'-']).decode().split('\f')[:-1]
src='\n'.join(f.read_text()for pat in ['chapters/*.tex','tables/*.tex','algorithms/*.tex']for f in sorted(P('.').glob(pat)))
keys=list(dict.fromkeys(k for s in re.findall(r'\\cite\{([^}]+)',src)for k in s.split(',')))
assert keys==re.findall(r'\\bibitem\{(\w+)\}',P('references.tex').read_text())==re.findall(r'@\w+\{(\w+),',P('references.bib').read_text())==[x['文献键']for x in rows('docs/Reference_Verification.csv')]
labs=set(re.findall(r'\\label\{((?:fig|tab|alg):[^}]+)',src))
missing=labs-set(re.findall(r'\\ref\{([^}]+)',src));assert not missing,missing
assert len(labs)==52 and len(keys)==44
assert not re.search(r'\b(?:C2|B3|I11|D4|P116|P406|W46|W47|STOP|GO|Batch1\d)\b|模拟盲审|护栏|放行门槛',src)
print('labelled figures, tables and algorithms all referenced',len(labs),'references in order',len(keys))
ab=P('frontmatter/abstracts.tex').read_text()
print('Chinese characters excl. keywords',len(re.findall('[\u4e00-\u9fff]',ab.split(r'\ChineseKeywords')[0])))
print('English word tokens excl. keywords',len(re.findall(r"\b[a-zA-Z]+(?:[-'][a-zA-Z]+)*\b",ab.split(r'\begin{EnglishAbstract}')[1].split(r'\EnglishKeywords')[0])))
for d in rows('docs/Figures.csv'):
 assert P(d['可编辑图']).is_file() and P(d['绘图脚本']).is_file()
 assert r'\n' not in P(d['可编辑图']).read_text()
titles=re.findall(r'\\section\{([^}]+)\}',src)
assert len(titles)==29
markers='12.74 3.14 21.12 15.83 20.67 16.93 24.61 90.01 69.34 63.61 83.11 91.74 92.33 8.16 25.87 3.82 28.07 28.04 28.57 25.16 25.21 7.05 5.14 6.16 4.44 19.43 18.04 1.57 1.79 3.07 2.98 17.37 46.94 70.50 52.92 52.60 4.95 26.55 16.77 2.60 0.0933 0.0121 0.9234 1.0560'.split()
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M='{http://schemas.openxmlformats.org/officeDocument/2006/math}'
word_xml=[];sides={};name='thesis_revision5'
for blind,n in [(0,name),(1,name+'_blind')]:
 z=zipfile.ZipFile(n+'.docx');assert z.testzip() is None
 styles={k.get(W+'styleId'):k for k in ET.fromstring(z.read('word/styles.xml')).iter(W+'style')}
 assert [int(styles['Heading'+str(i)].find('.//'+W+'sz').get(W+'val'))for i in (1,2,3)]==[30,28,28]
 root=ET.fromstring(z.read('word/document.xml'));word_xml.append(root)
 text=norm(''.join(w.text or '' for w in root.iter()if w.tag in [W+'t',M+'t']))
 for tag in ['ins','del','commentReference','vanish']:assert not root.findall('.//'+W+tag),tag
 for tag,num in [(M+'oMathPara',43),(W+'drawing',26),(W+'tbl',74)]:assert len(root.findall('.//'+tag))==num,tag
 for el in root.iter(W+'pgMar'):
  for k,t in dict(top=1701,left=1701,right=1701,bottom=1134,gutter=567).items():assert abs(int(el.get(W+k))-t)<=1
 inst=[(w.text or '').strip().split()[0] for w in root.iter(W+'instrText')]
 assert [inst.count(k) for k in ['TOC','PAGEREF','SEQ']]==[3,103,52]
 raw='\n'.join(z.read(f).decode()for f in z.namelist()if f.endswith(('.xml','.rels')))
 assert not re.search(r'research-user|/home/|file:/|算法搜索|博士学位|ALGXXX|CAPXXX|IDXYYY|REFXXX|SIGXXX|[待]填|w:trackRevisions',raw)
 meta=ET.fromstring(z.read('docProps/core.xml'))
 assert not any(e.text for e in meta if e.tag.endswith(('creator','lastModifiedBy')))
 pg=rendered(n+'.pdf')
 assert len(pg)==len(rows('results/pages_'+('bl' if blind else 'pdf')+'.csv'))
 ed='bl' if blind else 'pdf'
 for t in [ed, 'wb' if blind else 'wd']:
  info=rows('results/pages_'+t+'.csv')
  assert all(int(r['page'])%2==0 or int(r['characters']) for r in info)
  assert all(45<=float(r['left']) and float(r['right'])<=553 for r in info if int(r['characters']))
  print(t,'pages',len(info),'empty even pages',sum(int(r['characters'])==0 for r in info))
 pdf=norm(''.join(pg))
 assert '??' not in pdf and '�' not in pdf
 assert not any(t in pdf for t in ['博士学位','Doctoral','待填','/home/'])
 for v in [pdf,text]:
  for k in ['[本论文作者]','[论文作者学号]','[本论文导师]']:assert (k in v)==bool(blind),k
  for heading in titles:assert alnum(heading) in alnum(v),heading
  assert all(k in v for k in markers),[k for k in markers if k not in v]
 assert all(t in norm(pg[6-4*blind])for t in ['关键词','90.01','7.05','5.14','52.92'])
 assert all(t in norm(pg[8-4*blind])for t in ['KeyWords','90.01','7.05','5.14','52.92'])
 print(n,len(root.findall('.//'+M+'oMath')),'math objects, 43 displayed, 22 images, 103 contents fields;',len(markers),'numeric anchors')
 sides[n]=pg
 if P('tmp/'+n+'.pdf').exists():
  wr=rendered('tmp/'+n+'.pdf');sides['w'+n]=wr
  assert len(wr)==len(rows('results/pages_'+('wb' if blind else 'wd')+'.csv'))
  for i,key in [(6,'关键词'),(8,'KeyWords')]:
   assert all(t in norm(wr[i-4*blind]) for t in [key,'90.01','7.05','5.14','52.92','28.07','69.34'])
   assert not norm(wr[i+1-4*blind])
  arr=re.findall(r'\.{4,}\s*([0-9IVX]+)\s*$', '\n'.join(wr[10-4*blind:15-4*blind]),re.M)
  assert arr==list(json.loads(P('tmp/'+n+'/pages.json').read_text()).values()),len(arr)
  assert all(k in norm(''.join(wr)) for k in markers)
  print('Word render page numbers',len(arr),'verified against first field pass')
for pre in ['','w']:
 if pre+name not in sides:continue
 diff=[i for i,r in enumerate(sides[pre+name+'_blind'],1) if norm(r)!=norm(sides[pre+name][i+3 if i>2 else i-1])]
 n=len(sides[pre+name+"_blind"]);exc=[n-6,n]
 assert diff==exc,diff
 print(pre or 'pdf','anonymous text exceptions after removing preliminary leaves',diff)
def extract(x,tag):
 return [norm(''.join(t.text or '' for t in a.iter() if t.tag in [W+'t',M+'t']))for a in x.iter(tag)]
assert extract(word_xml[0],W+'tbl')[:-1]==extract(word_xml[1],W+'tbl')[:-1]
assert extract(word_xml[0],M+'oMath')==extract(word_xml[1],M+'oMath')
print('native Word maths and all tables excluding personal data form agree')
case=json.loads(P('figure_data/checked.json').read_text())
assert case['case']['sha256']==sha('figure_data/example.cif')
assert case['replay']==[1536,1525,11,1180]
a=rows('evidence/C2_target.csv')
assert len(a)==128 and [sum(int(q[c])for q in a)for c in ['C0','C2','net']]==[2130,2765,635]
for k in ['C0','C2']:
 n,x,y,_,_,j=case[k];print(k,'native, valid, joint',x,y,j,round(100*j/n,2),round(100*j/y,2))
for k,v in zip(['A00','A10','A01','A11'],[146,164,215,244]):
 a=[r for r in rows('evidence/ablation_requests.csv') if r['arm']==k]
 assert len(a)==288 and len({r['target']for r in a})==12
 assert sum(int(r['valid'])for r in a)==v
print('ablation counts verified')
x=rows('evidence/migration576.csv');y=rows('evidence/Cross_391.csv')
assert len(x)==576 and all(q['token_equal']=='True' for q in x)and sum(q['old_valid']==q['new_valid'] for q in x)==574
assert len(y)==391 and sum(q['fit']=='True' for q in y)==298
print('migration verified')
for k in ['fixed','six','auto']:
 z=rows('figure_data/system.csv');n=sum(int(p[k+'_unique'])for p in z);t=sum(float(p[k+'_seconds'])for p in z)
 assert [n,t,60*n/t]==case[k];print(k,n,t,60*n/t)

def reduction(a,b):return round(100*(1-float(b)/float(a)),2)
for task,base,what,answers in [('P406','D01','end_s',[7.05,5.14]),('W46','A1','wall_s',[6.16,4.44]),('W46','A1','core_s',[19.43,18.04]),('W47','G','wall_s',[1.57,1.79]),('W47','G','solver_s',[25.16,25.21]),('new','T','wall_s',[-.19,1.12]),('fixed','G','wall_s',[28.07])]:
 for prot,exp in zip((['fixed'] if task=='fixed' else ['native','hard']),answers):
  x=[q for q in rows('evidence/B3_Final_Experiment_Table.csv') if (q['实验'],q['协议'],q['对照'],q['指标'])==(task,prot,base,what)]
  assert len(x)==1 and reduction(x[0]['参照量'],x[0]['试验量'])==exp,(task,prot,x)
 print('time ratio from totals',task,base,what,answers)
for z in rows('evidence/phase2_effects.csv'):
 if (z['source'],z['control'],z['treatment'],z['metric'],z['subset'])==('minimal','Q','K','wall_s','all'):
  rate=reduction(z['base'],z['test']);assert rate==dict(W84=[3.07,2.98],S12=[3.25,3.29])[z['panel']][int(z['protocol']=='hard')]
  print('Q / K solver',z['panel'],z['protocol'],rate)
for z in rows('evidence/new_effects.csv'):
 if [z[k] for k in ('panel','test','ref','band','metric')]==['N18','Replay','QY','all','wall_s']:
  rate=reduction(z['ref_s'],z['test_s']);assert rate==[-.35,.53][int(z['protocol']=='hard')]
  print('QY vs Replay',z['protocol'],rate)
x=rows('evidence/TRF_audit.csv')[0]
assert reduction(x['B'],x['trf'])==17.37
assert [case['C'][i]-case['D'][i] for i in range(2,6)]==[0,0,0,2]
assert all(t>-.02 for t in case['quality_lcb'].values())
from collections import Counter
a=rows('evidence/paired_prefix.csv')
assert len(a)==len({x['request']for x in a})==3072
obs=Counter((not bool(x['first_token_index_0']),x['valid_raw']=='True',x['valid_constrained']=='True')for x in a)
assert obs=={(1,1,1):1791,(1,0,0):32,(0,0,1):640,(0,1,0):5,(0,1,1):334,(0,0,0):270}
c=json.loads(P('figure_data/paired_trace.json').read_text())['cases']
u,v=[c[k]['row']for k in ['C0','C2']]
assert all(u[x]==v[x]for x in ['prompt','request_id','sampling_seed','training_seed','reconstruction_seed','rng_stream_id','tape_sha256','condition'])
assert u['request_id']==case['case']['request'].split(':',1)[1]
assert next(i for i,(x,y)in enumerate(zip(u['token_ids'],v['token_ids'])) if x!=y)==49
assert [len(c[k]['graph_records']) for k in ['C0','C2']]==[127,108]
assert [c[k]['graph_records'][7]['edge'][1]for k in ['C0','C2']]==['5','4']
assert next(q['i']for q in c['C0']['graph_records']if q['oob'])==17
assert not any(q['oob']for q in c['C2']['graph_records'])
print('Verified 3072 paired sequences, net +635, ScGePt trace and 3 heading levels')
print('PASS')
