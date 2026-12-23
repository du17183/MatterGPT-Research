"""CPU screen all 50 matched-view policies on true archived complete arms."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from views import ROOT, EXPS, PROBE, GUARDS, SIGNATURES, candidates, transformed, signatures
from prefix_policy import prefixed
from diagnose import prior_pools
sys.path.insert(0,str(EXPS/'innovation2-cross-domain/src'))
from screen import Grammar,read,snapshot


def main():
    grammar=Grammar(read(snapshot)['stoi'])
    stats=defaultdict(Counter)
    records=[]
    for target,pool,base,view,old_n,new_n,species in prior_pools():
        old={j:signatures(words,species) for j,words in enumerate(prefixed(base))}
        alt={}
        for j,row in enumerate(view):
            if 'site_order' not in row:
                continue
            words=row['permuted_prompt_slices'].split()
            cut=next(i for i,w in enumerate(words) if w.isdecimal())
            part=transformed(words[:cut+1+PROBE],row['site_order'],grammar)
            if part is not None:
                alt[j]=signatures(part,species)
        assert not (set(alt)&{0,1,2})
        per_case={}
        for goal in SIGNATURES:
            for guard in GUARDS:
                selected,gain=candidates(list(old.values()),alt,[guard],goal)
                arm=f'{goal}|{guard}'
                label=stats[arm]
                original_or_full=not selected or len(selected)==sum('site_order' in r for r in view)
                label.update(switch=int(bool(selected)),changed_lanes=len(selected),known=int(original_or_full),
                             early_classes_added=gain,
                             known_net_d4=(new_n-old_n) if selected and original_or_full else 0,
                             b_kept=int(target=='JVASP-79050' and 4 not in selected))
                per_case[arm]=selected
        records.append(dict(target=target,pool=pool,cases=per_case))
    assert len(stats)==50 and len(records)==24
    data=dict(historical_pools=len(records),policy_count=len(stats),stats=stats,records=records)
    (ROOT/'raw/screen.json').write_text(json.dumps(data,indent=2)+'\n')
    for metric in ('quotient_wl','periodic','indexed_edges'):
        print(metric,stats[f'{metric}|periodic'])


if __name__=='__main__':
    main()
