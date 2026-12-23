from metrics import *
from switches import *
from itertools import product
assert not (B/'config/protocol.json').exists()
assert set(CELLS.values())=={''.join(z) for z in product('01',repeat=3)}
assert (B/'config/policy.json').read_bytes()==(E/'innovation2-i11-rescue/config/policy.json').read_bytes()
q=read(A/'independence.json')
assert q['n']==48 and q['tapes']==96 and not q['composition_overlap'] and not q['tape_overlap']
for k,d in rosters().items():
 assert d['count']==8 and d['checkpoint']==9301
 assert d['sha256']==hashlib.sha256((B/f'config/roster-{k}.json').read_bytes()).hexdigest()
base=['fixed',*CELLS,'ordinary']
rng=random.Random(174032)
base0=base.copy();rng.shuffle(base0)
orders={}
for i,g in enumerate('aecbdf'):
 # 6 Latin rows and their reversals. The first five even shifts and their
 # mirror images span all positions. Each group is perfectly balanced across seeds.
 r=(2*i)%10 if i<5 else 7
 order=[base0[(j+r)%10] for j in (0,1,9,2,8,3,7,4,6,5)]
 orders[g]=order
panels=[]
for k,order in enumerate(('aecbdf','fdbcea','cae')):
 for i,g in enumerate(order):
  block='formal-'+g
  seq=orders[g] if k==0 else orders[g][::-1]
  if k==2:seq=[n for n in seq if n in ('six','fixed','dp','auto')]
  panels.append(dict(block=block,k=k,seed=rosters()[block]['seeds'][k%2],order=seq,kind='repeat' if k==2 else 'formal'))
assert len(panels)==15 and sum(len(x['order']) for x in panels)==132
save(B/'config/protocol.json',dict(arms=base,cells=CELLS,factors=['D shared D4 warmup via geometry fork','P total energy only for P0','C frozen auto import policy from rescue'],
 order=panels,deadline_seconds=180,cores=[0,2,4,6,8,10,12,14,16],workers=6,checkpoint=9301,slots=3,candidates={n:3 if n=='fixed' else 6 for n in base},
 strata='Original sampler picks 48 new reduced compositions. Within each binary/ternary/quaternary stratum sort by atom declarations and alternate the low, middle, high thirds across two panels each. No exclusions based on outcomes. Two fresh seed rounds. A,C,E additionally repeat first tape for four prespecified arms as noise diagnostic, never pooled in primary results.',
 timing='Fresh process runtime.start to last pool delivered per block. No OS cache flush. Single serial GPU, no retries, no refit or test selection.',
 primary='Same gates applied separately for both six-panel rounds. auto vs fixed strictly >10% for every panel, no loss in valid, eform, gap, joint vs fixed within any panel. Pooled speed >=5% vs faster of fixed/six, strictly faster than dp and no quality loss vs six per round. Require six proposal, solver, physics and D4 parity. Show vs six separately. No pooled rescue.',
 estimation='Exact cell contrasts within pair for all three switches. Report marginal wall saving, single addition, removal from full, 2- and 3-way interactions and Shapley time allocation. Use 6 independent composition panels as paired clusters for bootstrap, keeping both seeds. 3 repeat panels only descriptive. Report per-load variation. No post hoc replacements.',
 identity='No training, no Batch05 or R3, no changed physics. Reuse I11 guard across all arms. Fixed original 3 proposals. All other arms original 6, at most three B3 slots.'))
print('sealed',len(panels),panels[0])
