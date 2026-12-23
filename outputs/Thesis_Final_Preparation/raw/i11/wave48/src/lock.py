from metrics import *
from switches import *
assert not (B/'config/protocol.json').exists()
assert (B/'config/policy.json').read_bytes()==(E/'innovation2-i11-rescue/config/policy.json').read_bytes()
q=read(A/'independence.json')
assert q['n']==q['tapes']==48 and not q['composition_overlap'] and not q['tape_overlap']
for k,d in rosters().items():
 assert d['sha256']==hashlib.sha256((B/f'config/roster-{k}.json').read_bytes()).hexdigest()
 assert read(B/f'config/roster-{k}.json')==read(B/f'config/roster-{k[0]}-large.json')[:d['count']]
base=list(CELLS);rng=random.Random(37162591)
labels=base.copy();rng.shuffle(labels)
blocks=list(rosters());blocks.remove('a-ref');rng.shuffle(blocks);blocks.insert(0,'a-ref')
rows=[]
for i,s in enumerate(blocks):
 seq=[labels[(i+j)%5] for j in (0,1,4,2,3)]
 if i//5%2:seq.reverse()
 rows.append(dict(block=s,k=0,order=seq))
assert len(rows)==18
save(B/'config/protocol.json',dict(arms=base,order=rows,deadline_seconds=180,
 cores={6:[0,2,4,6,8,10,12,14,16],3:[0,2,4,10,12,14,16]},slots=3,candidates={n:3 if n=='fixed' else 6 for n in base},
 strong={'plain':'fixed D + energy submodule + ordinary deferred imports','jit':'fixed D + energy submodule optimized via torch.jit.optimize_for_inference + ordinary deferred imports','auto':'frozen I11 including historical shared plan, freeze(func), calibrated imports'},
 timing='Fresh process runtime.start to last pool D4 delivered. No OS cache flush. Serial RTX 4090, same input and sampling tape for each method. No retry or tuning.',
 scope='Transfer only. Three disjoint 16-target panels on three seeds. Matched prefixes for N=4,8. Change one factor, checkpoint OR CPU lanes OR N. These are not 18 independent samples. No training. Unchanged C2/B3/E3/D4 and no R3.',
 primary='Report blockwise and pooled auto against fixed, six, plain, jit separately, paired effects, range and sign by panel. Require same-budget full output, solver and quality parity. Report fixed >10% strict and valid/eform/gap/joint floors per block descriptively, do not replace prior formal tests. No claim of superiority to standard combinations if gains change sign across loads without independent confirmation. No post hoc arm choice.'))
print(rows[0])
