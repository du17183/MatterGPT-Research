"""Localize trajectory changes to the single calibrated free action."""
from collections import Counter
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'raw'


def read(path):
    return json.loads(path.read_bytes())


def first(words):
    split=next(i for i,x in enumerate(words) if x.isdecimal())
    return words[split+1] if len(words)>split+1 else None


def main(phase='dev'):
    assert phase in ('dev','formal')
    group={}
    for block in ('abc' if phase=='dev' else 'abcdef'):
        runs=[RAW/f'live-{phase}-{block}-{variant}' for variant in ('fused','blend')]
        if not all((p/'runtime.json').exists() for p in runs):
            continue
        totals=Counter()
        for i in range(8):
            entries=[read(r.with_name(r.name+'-generate')/f'proposal-ledger/{i:03d}.json') for r in runs]
            old,new=[r['proposals'] for r in entries]
            for lane,(front,back) in enumerate(zip(old,new,strict=True)):
                altered='site_order' in front
                assert altered==('site_order' in back)
                assert front.get('site_order')==back.get('site_order')
                assert front['target_id']==back['target_id'] and front['tape_sha']==back['tape_sha']
                a=front.get('permuted_prompt_slices',front['slices']).split()
                b=back.get('permuted_prompt_slices',back['slices']).split()
                moved=first(a)!=first(b)
                assert a==b or moved,(block,i,lane)
                assert altered or not moved,(block,i,lane)
                totals.update(total=1,permuted=int(altered),new_first_token=int(moved),
                              new_first_admitted=int(moved and lane in entries[1]['selected']))
        group[block]=totals
    suffix='' if phase=='dev' else '-formal'
    (RAW/f'first-action-audit{suffix}.json').write_text(json.dumps(group,indent=2)+'\n')
    print(group)


if __name__=='__main__':
    main(*sys.argv[1:])
