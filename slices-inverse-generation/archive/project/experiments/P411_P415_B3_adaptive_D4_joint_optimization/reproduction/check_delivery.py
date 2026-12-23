"""Read-only checks for the stop decision and reporting artifacts."""
from pathlib import Path
import csv
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
P414 = ROOT / 'P414_independent_online_confirmation'
P415 = ROOT / 'P415_final_contribution_decision'
EXPECTED = '''
README.md Reconstruction_Redundancy.csv Oracle_Upper_Bound.csv Adaptive_D4_Algorithm.md
Cost_Aware_Ranking_Algorithm.md Dual_Level_Budget_Algorithm.md Algorithm_Pseudocode.md
Strong_Baseline_Results.csv Algorithm_Ablation.csv Fixed_Request_Results.csv Fixed_Budget_Results.csv
Online_End_to_End_Results.csv Quality_Diversity_Results.csv Throughput_Recovery.csv B3_D4_Interaction.csv
Independent_Confirmation.csv Paired_Effects.csv Compute_Cost_Summary.md Literature_Comparison.md
Claim_Evidence_Matrix.md Second_Contribution_Definition.md Thesis_Recommendation.md GO_STOP_Decision.md
'''.split()


def rows(path):
    with path.open(newline='') as handle:
        return list(csv.DictReader(handle))


def main():
    for name in EXPECTED:
        assert (P415 / ('P415_' + name)).stat().st_size > 0, name
    for f in (ROOT / 'manifests').glob('*.sha256'):
        digest, path = f.read_text().strip().split(maxsplit=1)
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, path
    locked = json.loads((P414 / 'P414_Frozen_Algorithm_Config.json').read_text())
    assert not locked['admitted']
    for name in ('Independent_Confirmation', 'Online_End_to_End_Results', 'B3_D4_Interaction'):
        entries = rows(P415 / f'P415_{name}.csv')
        assert entries[0]['status'] == 'NOT_RUN' and float(entries[0]['gpu_h']) == 0.0
    main_replay = rows(P415 / 'P415_Strong_Baseline_Results.csv')
    dev = [x for x in main_replay if x['geometry_relative_lo'] and x['policy'] != 'A0_full']
    assert len(dev) == 29 and all(float(x['geometry_relative_lo']) < -0.05 for x in dev)
    manifest = rows(ROOT / 'raw/CIF_snapshot_manifest.csv')
    assert len(manifest) == 1180
    assert len(list((ROOT / 'raw/endpoint_cif').rglob('*.cif'))) == 774
    print(f'PASS: {len(EXPECTED)} required files, 29 failed diversity guards, 1180 CIF references, P414/GPU not run')


if __name__ == '__main__':
    main()
