"""CPU artifact invariants for the reported conclusions."""
import csv
import json
from pathlib import Path

h=Path(__file__).resolve().parents[1]
a=h.parent/'P120_periodic_geometry_feasibility'
def read(p):
    return json.loads(p.read_text())
def ledger(p):
    with p.open() as f:
        return list(csv.DictReader(f))
c=read(a/'data/census.json')
assert c['rows']==len(ledger(a/'data/roster.csv'))==25225
assert c['observed_e2_classes']==len(ledger(a/'data/e2_geometry_groups.csv'))==25144
assert c['shape_sites_groups']==52 and c['shape_sites_same_header_groups']==21
assert c['shape_sites_same_header_test_groups']==3 and c['unknown_e2_comparisons']==8
assert sum(int(x['source_rows']) for x in ledger(a/'data/geometry_modes.csv'))==25225
d={i:read(h/'data'/f'{i}_decision.json') for i in 'ABCDEFGHIJ'}
assert all(x['GPU_h']==0 and x['wall_s']>0 for x in d.values())
assert all(x['status'].startswith('STOP') for x in d.values())
assert len({x['seed'] for x in d['A']['rows']})==3 and len(d['A']['rows'])==12
assert d['B']['full']['n']==105 and d['B']['cal_unique']==76
assert d['C']['samples']==5 and d['C']['statistics']['PASS']==5
assert len(ledger(h/'data/F_orbit.csv'))==192 and d['F']['exact_graph_status']['UNKNOWN']==2
assert d['G']['soft_improvement_with_shorter_contacts']==64 and d['G']['by_mode']['native_Stage2']['DIFFERENT']==23
assert d['H']['test_complete']==33 and d['H']['projected_gradient_regressions']==14
assert d['I']['status_counts']['TRANSFERRED']==315 and d['I']['match']==110
assert d['J']['best_deployable_simulated_saving']==0. and d['J']['routes']['J_oracle_zero_overhead']['time_saving']<.001
assert len(list(a.glob('P120_*')))==12
assert len(list(h.glob('P121_*.md')))==14
print('P120/P121 report, row counts, qualification counts, and resource counters verified')
