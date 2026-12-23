from base13 import *
from itertools import groupby
from operator import itemgetter
import platform
c=Counter();seeds=[];failed={}
for (exp,r,pool),group in groupby(enumerate(rows(R/'ledger.csv'),2),lambda x:itemgetter('exp','run','pool')(x[1])):
 root=E/exp/'raw'/r
 q=read(root/pool/'queue.json')
 fp=root.with_name(r+'-generate')/'proposal-ledger'/(pool[-3:]+'.json')
 have=exp.startswith('innovation2-batch') and fp.exists()
 ps=read(fp)['proposals'] if have else q
 for row,d in group:
  x=ps[int(d['idx'])];assert sha(x['slices'] or '')==d['sha']
  if d['native']=='0':failed[d['sha']]=x['slices']
  t=next((z for z in q if z['request_id']==d['request']),{}) if d['slot']=='1' else {}
  seeds.append(dict(ledger_row=row,sha=d['sha'],seed=x.get('seed','UNKNOWN'),sample=x.get('sampling_seed','UNKNOWN'),tape=x.get('tape_sha','UNKNOWN'),reconstruct=t.get('reconstruction_seed','UNKNOWN'),source='ledger' if have else 'queue'))
save(D/'seed_index.csv',seeds)
dump(R/'non_native.json',failed)
obs={z['row']['group']:z for z in lines(R/'sources.jsonl')}
with (R/'isolated_views.jsonl').open('w') as f:
 for x in lines(T/'data/views.jsonl'):
  if x['group'] in obs:
   for i,ids in enumerate(x['views']):assert sha(textof(ids))==obs[x['group']]['views'][i]['hash']
   print(json.dumps(x),file=f)
paths=[T/'Batch12_SHA256SUMS',T/'data/views.jsonl',T/'raw/numerical_flags.jsonl',T/'raw/native_replay.jsonl',T/'data/quarantine.csv',Q/'data/mp20-public-train.csv',next(P.glob('P96_*/data/P96_historical_8100_results.csv')),next(P.glob('P104_*/reports/P104_quarantined_geometry_pairs.csv')),next(P.glob('P81_*/manifests/initialization_exposure.csv')),E.parent/'archive/project/p15_20261122/src/constraints.py',E/'innovation2-wave8/config/c2-snapshot.json',E/'innovation2-graph-edit-wave41/src/periodic.py',E/'innovation2-wave8/src/grammar_snapshot.py',REF/'local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/src/slices/tobascco_net.py',*sorted(E.glob('innovation2-batch[01][0-9]/raw/blocks.json'))]
for k in ['P74_*/src/matrix74.py','P96_*/src/matrix_solver.py','P102_*/src/periodic_graph_analysis.py','P160_*/src/systems166.py','P167_*/src/formal173.py','P174_*/src/gain179.py','P30_*/src/mask30.py','P96_*/src/reconstruction_backend.py']:
 paths.append(next(P.glob(k)))
paths.append(next((E.parent/'archive/early').glob('*p10/src/voltage_graph.py')))
with (B/'config/upstream.sha256').open('w') as o:
 for path in paths:print(sha(path.read_bytes()),'',os.path.relpath(path,B),file=o)
print(len(paths),len(seeds),len(failed))
