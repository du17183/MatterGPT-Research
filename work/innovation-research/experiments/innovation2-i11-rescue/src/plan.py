"""Generate removable call sites from observed imports. Search their joint activation costs."""
import ast,json,hashlib,itertools,statistics,sys
from pathlib import Path
B=Path(__file__).resolve().parents[1]
stages=['geom','p0','alignn']
def discover(s):
 rows=json.loads((B/f'raw/profile-{s}-trace.json').read_text())['trace']
 actions=[];caps=set()
 for c,m,l,ms,p in rows:
  if c.startswith('torchmetrics.') and m=='torchmetrics.utilities.imports' and '_MATPLOTLIB_AVAILABLE' in l:
   caps.add(c);continue
  if c.split('.')[0] not in ('slices','jarvis','alignn','benchmark'):continue
  if not (m=='matplotlib.pyplot' and not l or m.startswith(('sklearn.','pymatgen.analysis.dimensionality')) and l):continue
  code=Path(p).read_bytes();tree=ast.parse(code)
  parent={x:n for n in ast.walk(tree) for x in ast.iter_child_nodes(n)}
  if not l:
   syms=[x.asname for n in tree.body if isinstance(n,ast.Import) for x in n.names if x.name==m and x.asname]
  else:
   syms=[x.name for n in tree.body if isinstance(n,ast.ImportFrom) and n.module==m for x in n.names if not x.asname]
   if syms!=l:continue
  uses=[];safe=True
  for x in ast.walk(tree):
   if not isinstance(x,ast.Name) or x.id not in syms:continue
   a=parent[x]
   if not ((not l and isinstance(a,ast.Attribute) and a.value==x) or (l and isinstance(a,ast.Call) and a.func==x)):safe=False
   while a!=tree and not (isinstance(a,ast.FunctionDef) and x in a.body):x,a=a,parent[a]
   if a==tree:safe=False
   else:uses.append(a.name)
  if safe and uses:
   item=dict(op='call' if l else 'plot',caller=c,source=p,sha256=hashlib.sha256(code).hexdigest(),module=m,fields=l,uses=sorted(set(uses)))
   if item not in actions:actions.append(item)
 if caps:actions.append(dict(op='cap',consumers=sorted(caps)))
 return actions
if __name__=='__main__':
 if sys.argv[1]=='build':
  plans={}
  for s in stages:
   a=discover(s);print(s,[(r['op'],r.get('module')) for r in a])
   plans[s]={'ordinary':[r for r in a if r['op']!='cap'],'all':a}
   for i in range(2**len(a)):plans[s][str(i)]=[r for j,r in enumerate(a) if (i>>j)&1]
  (B/'config/menu.json').write_text(json.dumps(plans,indent=1))
 else:
  out={};menu=json.loads((B/'config/menu.json').read_bytes())
  for s in stages:
   scores=[]
   for j,a in menu[s].items():
    if not j.isdigit():continue
    rows=[json.loads((B/f'raw/profile-{s}-test{j}-{i}.json').read_bytes()) for i in range(3)]
    assert all(len(r['events'])>=len(a) for r in rows)
    costs=[r['cold'] for r in rows]
    scores.append(dict(mask=j,t=costs,median=statistics.median(costs),size=len(a),loaded=rows[0]['loaded']))
   lim=min(q['median'] for q in scores)+.060
   top=min((q for q in scores if q['median']<=lim),key=lambda v:(v['size'],v['median'],v['mask']))
   print(s,top['mask'],round(top['median'],3),top['loaded'])
   out[s]=dict(auto=menu[s][top['mask']],ordinary=menu[s]['ordinary'],scores=scores,mask=top['mask'])
  (B/'config/policy.json').write_text(json.dumps(out,indent=1))
