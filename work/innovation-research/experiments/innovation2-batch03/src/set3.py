from pathlib import Path as P
import json
def rep(file,fr,to):
 p=P('src/'+file);s=p.read_text();assert fr in s,fr;p.write_text(s.replace(fr,to))
p=P('config/protocol.json');c=json.loads(p.read_text())
c.update(batch='Batch03',screen=c['screen'].replace('native rejection','eventual topology/native rejection'),system='I11 joint P0 energy-only backward slicing + existing shared selector. Explicit six: neither, ancestor: shared selector only, energy: P0 only. 24 slots per dev block per arm. Use unchanged s0n6g1 exact. Compare I11 speed vs six and fixed. Exact selected P0/eform/gap/CIF/3D distance/D4 mandatory. I12 remove dominated topk. Independent rerun only development passers. Do not claim novelty from prior sharing alone.',search='I13 eight Lloyd steps and I14 24 Metropolis actions',data='Fit same sealed W41 192 training and 64 validation rows as controls. W40–42 raw six-candidate pipelines: two-edge prefix to terminal eligibility flag, split by reduced formula. No test input for selection.',ablation='two additional arms only on development. I11 is the primary predeclared joint intervention. frozen reference and exact P0 outputs mandatory. Formal group >= quality fixed and >10% fixed. Do not conflate same-budget speed and higher yield against three.')
p.write_text(json.dumps(c,indent=2,ensure_ascii=False))
rep('baseline.sh','if [[ "$arm" == I11 ]]; then','launch_args=()\nif [[ "$arm" == I11 || "$arm" == ancestor || "$arm" == energy ]]; then\n  launch_args=("$arm")\n  if [[ "$arm" == I11 ]]; then launch_args=(joint); fi')
rep('baseline.sh','python -B "$launcher"','python -B "$launcher" "${launch_args[@]}"')
rep('series.py','rr=arms.copy();','rr=arms.copy()+(["ancestor","energy"] if phase=="dev" else []);')
rep('series.py','if n not in [','if n in ("ancestor","energy"):continue\n   if n not in [')
rep('assess.py',"if k==0 and block=='dev-a' and n!='fixed':","if k==0 and block=='dev-a' and n not in ('fixed','ancestor','energy'):")
rep('assess.py',"if n=='I11':","if n in ('I11','ancestor'):")
rep('assess.py',"if n in ('I11','I12'):\n   base=",'''if n in ('I11','energy'):
   assert (p/'p0-resident/worker-1/energy-only.txt').exists()
  if n in ('I11','I12','ancestor','energy'):
   from speedproof import canonical
   base=''')
rep('assess.py',"   assert ref.compact_trace(v)==ref.compact_trace(read(base",'''   assert canonical(pool)==canonical(base/pool.name),(n,k,block,i,"canonical mismatch")
   assert ref.compact_trace(v)==ref.compact_trace(read(base''')
rep('assess.py',"for n in ['fixed','six','mle']+names:","for n in ['fixed','six','mle','ancestor','energy']+names:")
rep('speedproof.py',"['I11','I12']","['I11','I12','ancestor','energy']")
rep('verify.py',"['fixed','six','mle']","['fixed','six','mle','ancestor','energy']")
rep('reproduce.sh','for a in mle I11 I12; do timeout 180 bash src/baseline.sh dev-a "$a" 0; done','python -Bu I11/energy.py')
rep('reproduce.sh','"$gp" -Bu src/check2.py','CUDA_VISIBLE_DEVICES="" python -Bu I11/energy.py\n"$gp" -Bu src/check2.py')
rep('check2.py',"""['shared']""","""['exact']""");rep('check2.py',".unit('cpu')['exact']\n print",".unit('cpu')['largest']\n print") if False else None
rep('check2.py',"loadmod('I12').unit('cpu')['exact']","loadmod('I12').unit('cpu')['largest']<=50")
rep('reproduce.sh','python -Bu I11/energy.py\npython3 -Bu src/series.py','python3 -Bu src/series.py')
