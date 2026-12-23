"""Measure what an exact-string-only exclusion can directly address in Q01."""
from collections import Counter
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
Q07=ROOT.parent/'innovation2-q07/raw/attribution.json'


def main():
    cases=json.loads(Q07.read_bytes())['targets']
    result=Counter()
    by=[]
    for row in cases:
        pairs=row['pairs']
        same=[p for p in pairs if p['exact_sequence']]
        repeat=[p for p in pairs if p['final_pair_match'] is True]
        result.update(pools=1,sequence_duplicate_pairs=len(same),reconstructed_duplicate_pairs=len(repeat),
                      exact_and_structural_pairs=sum(p['exact_sequence'] for p in repeat),
                      sequence_dup_pools=int(bool(same)),coverage_pool=int(bool(same) and row['ceiling']<3),
                      oracle_slack_at_exact_collision=int(bool(same))*(3-row['ceiling']))
        by.append(dict(target=row['target'],exact_pairs=len(same),duplicate_pairs=len(repeat),
                       oracle=row['ceiling'],actual=row['a3']))
    print(result)
    (ROOT/'raw/sequence-screen.json').write_text(json.dumps(dict(totals=result,rows=by),indent=2)+'\n')


if __name__=='__main__':
    main()
