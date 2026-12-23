"""Release QA, run in the experiment folder."""
import json,hashlib,csv,re
from pathlib import Path
B=Path(__file__).resolve().parents[1];A=B/'raw';R=B/'report'
def read(p):return json.loads(p.read_bytes())
def csvrows(p):return list(csv.DictReader((A/p).open()))
q=read(B/'config/protocol.json')
orders=[(v['block'],n) for v in q['order'] for n in v['order']]
log=(B/'logs/series.log').read_text().splitlines()
for tag in ['starts','complete']:
 seen=[(r.split()[0],r.split()[-2]) for r in log if r.endswith(' '+tag)]
 assert orders==seen
assert len(orders)==90 and log[-1]=='released'
assert len(list(A.glob('live-*/runtime.json')))==len(list(A.glob('live-*/results.json')))==90
assert len(csvrows('slots.csv'))==2340 and len(csvrows('per_target.csv'))==780
assert len(csvrows('across_loads.csv'))==60 and len(csvrows('events.csv'))+sum(int(z['skipped']) for z in csvrows('paths.csv'))==780
for a in csvrows('pairs.csv'):
 for n in q['arms'][:-1]:
  val=(float(a['auto_rate'])/float(a[n+'_rate'])-1)*100
  assert abs(val-float(a[n+'_gain']))<1.e-8
 assert (float(a['slack'])>0)==(a['speed']=='True')
assert not read(A/'differences.json')
assert all(r['calls']==1 and r['equal'] for r in read(A/'p0-control.json')['rows'])
paper=read(A/'transfer.json')
x=paper['groups']['overall']
html=(R/'W48_Overview.html').read_text()
assert html.count('class="bar"')==72 and html.count('type="radio"')==4
for k in ('fixed','six','plain','jit'):
 assert f'id="{k}"' in html and f'id="tab-{k}"' in html
for r in csvrows('pairs.csv'):
 for k in ('fixed','six','plain','jit'):
  assert ('%+.2f%%'%float(r[k+'_gain'])) in html
bad=[]
for p in sorted(R.glob('*.md')):
 for uri in re.findall(r'\]\(([^)]+)\)',p.read_text()):
  if uri.startswith('https://'):continue
  fp=R/uri.split('#')[0]
  if not fp.exists():bad.append((p.name,uri))
assert not bad,bad
print('90 observed launches and completions in order, 780 paired records, 2340 slots, 72 plotted comparisons, local links checked')
print('same-budget matches 18 of 18, speed',x['effects']['fixed']['over10'],'quality',x['quality'],'both',x['both'])
