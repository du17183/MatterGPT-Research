"""Read-only validation of the sealed run's products and stage boundaries."""
from csv import DictReader
from hashlib import sha256
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
F=ROOT/'P437_final_decision'
EXPECTED='''README.md 20_Directions_Registry.csv 20_Directions_Comparison.csv Literature_Audit.md
Historical_Deduplication.md B3_Source_Changes.csv CPU_Pilot_Results.csv Top5_Deep_Validation.csv
Independent_Confirmation.csv Gradient_Accuracy.csv Trajectory_Consistency.csv Physical_Evaluation_Budget.csv
Runtime_Results.csv Memory_Results.csv Algorithm_Combination_Analysis.md Second_Contribution_Ranking.md
Final_Algorithm_Definition.md Thesis_Contribution_Recommendation.md GO_STOP_Decision.md Next_Research_Directions.csv'''.split()


def verify_manifests():
    for p in (ROOT/'manifests').glob('*.sha256'):
        for line in p.read_text().splitlines():
            h,k=line.split('  ',1)
            assert sha256((ROOT/k).read_bytes()).hexdigest()==h,k
    for x in json.loads((ROOT/'manifests/micro_roster.json').read_text()):
        data=(ROOT/'manifests/frozen_inputs'/(x['case']+'.json.gz')).read_bytes()
        assert sha256(data).hexdigest()==x['sha'],x['case']


def main():
    verify_manifests()
    for f in EXPECTED:assert (F/f'P437_{f}').stat().st_size>0,f
    with (F/'P437_20_Directions_Comparison.csv').open() as stream: directions=list(DictReader(stream))
    assert [x['id'] for x in directions]==[f'B{i:02}' for i in range(1,21)]
    assert {x['id'] for x in directions if x['local_decision']=='ALREADY_COVERED'}=={'B06','B15','B19'}
    with (F/'P437_CPU_Pilot_Results.csv').open() as stream:
        pilots=list(DictReader(stream))
    assert len(pilots)>300
    for p in pilots:
        if p.get('level')=='STAGE2_CAPPED' and p.get('status')=='MEASURED':
            assert int(p['physical'])<=1500 and int(p['physical_limit'])==1500,p
    line=[p for p in pilots if p['id']=='B14' and p.get('level')=='AUTHENTIC_REQUEST_TRACE' and p['arm']=='A2']
    assert len(line)>0
    devroot=ROOT/'full/development'
    if (devroot/'effects.csv').is_file():
        with (devroot/'paired_receipts.csv').open() as stream: raw=list(DictReader(stream))
        assert len({t['case'] for t in raw})==12
        assert len(raw)==96
        for r in raw:
            p=ROOT/r['receipt']
            summary=json.loads(p.read_text())
            assert float(r['wall_s'])>=0 and summary['arm']==r['arm']
            if r['arm'].startswith('hard_'):
                assert all(z['physical_scalar_evaluations']<=15000 for z in summary.get('optimizer',[]))
            if r['cif']:
                assert sha256(Path(summary['cif']).read_bytes()).hexdigest()==r['cif'],p
        devgate=json.loads((ROOT/'manifests/full_development_gate.json').read_text())
        if not devgate['admitted']:assert not (ROOT/'full/independent').exists()
    assert '0 GPU' in (F/'P437_README.md').read_text()
    print('PASS',len(directions),'directions,',len(pilots),'pilot rows,',len(EXPECTED),'named deliveries')


if __name__=='__main__':main()
