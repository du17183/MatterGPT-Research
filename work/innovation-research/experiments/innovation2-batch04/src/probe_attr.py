from import_cost import *
sys.path[:0]=[str(B/'I11'),str(E/'innovation2-wave2/src')]
import tempfile,resident_proxy
path=next(ref.glob('recovery_assets/restored/experiments/P407_*/runtime/nequip/NequIP-OAM-L-*.pth'))
resource=dict(upstream=ref/'local_runs/run-fetch-resumed/assets/SLICES-v4.0.2',model_l=path,evaluators=next(ref.glob('recovery_assets/extracted/supplement/d4-alignn-*/experiments/P76_*/evaluators')))
with tempfile.TemporaryDirectory(dir=B/'raw') as tmp:
 t=time.perf_counter()
 if 'lazy' in sys.argv:
  import proxy
  resident_proxy.setup=proxy.setup
 p=resident_proxy.setup(ref/'.rebuild_local/local-candidate-pool.py','alignn',Path(tmp),resource)
 print('wall',time.perf_counter()-t)
 if 'lazy' in sys.argv:
  print((Path(tmp)/'deferred.json').read_text())
  for q in sorted((E/'innovation2-batch03/raw').glob('live-dev-*-six/pool_*/evaluation/work/endpoint_records.json')):
   rows=[r['geometry'] for r in json.loads(q.read_bytes()) if r['geometry']['valid']]
   if not rows:continue
   prev=[json.loads(v) for v in (q.parent/'alignn/predictions.jsonl').read_text().splitlines()]
   for g,b in zip(rows,prev,strict=True):
    new=p(g); assert all(new[x]==b[x] and b[x]!=None for x in ('gap','eform','identity','structure_sha256'))
    print(g['structure_sha256'],b['eform'],b['gap'],flush=True)
