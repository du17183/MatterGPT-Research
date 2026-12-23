"""Track permutation slots at frozen C2, topology preference, and actual B3 admission."""
from collections import Counter
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
SOURCES={
    4:('live',('orbit',)),7:('verified',('pool','exact')),
    8:('live',('two-view',)),9:('live',('prefill',)),10:('live',('coverage',)),
}


def read(path):
    return json.loads(path.read_bytes())


def state(row):
    return dict(native=row['native_parse'],preferred=row['eligible'],
                rank=row['winding_rank'],components=row['components'],
                admitted=row['kept_slot'] is not None,status=row['status'])


def main():
    report={}
    for number,(tag,arms) in SOURCES.items():
        raw=EXPS/f'innovation2-cross-wave{number}'/'raw'
        for arm in arms:
            counts=Counter()
            details=[]
            for group in 'abc':
                prefix=f'{tag}-dev-{group}'
                alt=raw/f'{prefix}-{arm}'
                if not (alt/'runtime.json').exists():
                    continue
                for i in range(8):
                    name=f'{i:03d}.json'
                    comparison=[]
                    for method in ('six',arm):
                        ledger=read(raw/f'{prefix}-{method}-generate'/'proposal-ledger'/name)
                        comparison.append(ledger['proposals'])
                    for left,right in zip(*comparison,strict=True):
                        if 'site_order' not in right:
                            continue
                        before,after=state(left),state(right)
                        counts.update(perm_slots=1,
                                      native_before=int(before['native']),
                                      preferred_before=int(before['preferred']),
                                      admitted_before=int(before['admitted']),
                                      native_after=int(after['native']),
                                      preferred_after=int(after['preferred']),
                                      admitted_after=int(after['admitted']),
                                      preferred_not_admitted=int(after['preferred'] and not after['admitted']),
                                      lost_preferred=int(before['preferred'] and not after['preferred']),
                                      gained_preferred=int(after['preferred'] and not before['preferred']))
                        details.append(dict(group=group,target=right['target_id'],slot=right['proposal_index']+1,
                                            before=before,after=after))
            report[f'{number}-{arm}']=dict(counts=counts,details=details)
            print(number,arm,dict(counts))
    (ROOT/'raw/admission-attribution.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
