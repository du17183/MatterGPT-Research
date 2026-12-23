from pathlib import Path
import json,hashlib,os
home=Path(__file__).resolve().parents[1]
files=['src/'+t for t in ('base.sh','go.sh','inputs44.py','roster44.py','compare44.py','monitor44.py','pools44.py','runtime44.py','strict44.py')]
files+=['config/'+t for t in ('locked-inputs.json','schedule.json','micro.json','candidate-order.json','exclusion.json')]
files+=['env/strict/build/batch_reduce.so']
for e in ['E1','E0','Eorig']:
    receipts=[json.loads(p.read_bytes()) for p in sorted((home/'raw'/('strict-'+e)).glob('*/receipt.json'))]
    assert len(receipts)==6
    for a,b in zip(receipts[::2],receipts[1::2]):
        assert a['stage2'][0]['states']==b['stage2'][0]['states'] and a['result']['cif_sha256']==b['result']['cif_sha256']
cfg=dict(sources={n:hashlib.sha256((home/n).read_bytes()).hexdigest() for n in files},
    CPU=[2,4,6,12],worker="persist 3-process ordered scalar pool with resident decoder. A1=A4",
    roster="first four arriving at optimizer by shuffled size band",protocol="Native, default maxfun=15000, epsilon=1e-8. Hard separately.",
    implementations="frozen original A3 using strict build. Lean A0/1/2 reuse resident D01 decoder without instantiating the B3-specific Kernel. Keep all GC and helper overhead inside total P96. No subtracting to claim a gain.",
    timing="primary full steady P96 entry to return, paired ratio of sums of within-composition medians, all trials including first. Process CPU+worker CPU+reaped CPU, sampled active RSS. Bootstrap 20000 by composition, stratified.",
    numeric="exact bitwise arrays/trace, additional descriptive tolerance (rtol 1e-7, atol 1e-9) same aligned arrays. Frozen bidirectional matcher and P96 acceptance independent. No change to physical thresholds.",
    bridge="exclude all qualification/bridge/micro/strict budget runs. Bridge only checks numerical endpoints on one input per band. No timing comparison across stacks.",
    seed=44002731,bootstrap_seed=441212,reference_arms=['A0','A1','A2'],b3='A3')
out=home/'config/sealed.json'
assert not out.exists()
out.write_text(json.dumps(cfg,indent=2)+'\n')
