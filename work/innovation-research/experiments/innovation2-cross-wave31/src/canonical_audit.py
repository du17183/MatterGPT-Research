"""Count Q07-normalized duplicates for six fully generated, native-valid rows."""
from collections import Counter
import json
from pathlib import Path
import sys

EXPS=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(EXPS/'innovation2-routing-ablation/src'),str(EXPS/'innovation2-routing-diverse-select/src')]
from canonical_voltage import canonical
from pool_selection import structure


def run(path, arm):
    result={}
    for phase in ('dev','formal'):
        blocks={}
        pool_details={}
        for folder in sorted((path/'raw').glob(f'live-{phase}-*-{arm}-generate')):
            ref=folder.with_name(folder.name.replace(f'-{arm}-generate','-six-generate'))
            if not (ref/'results.json').exists() or not (folder/'results.json').exists():
                continue
            metrics={}
            row_signatures={}
            for label,root in (('six',ref),(arm,folder)):
                totals=Counter()
                row_signatures[label]=[]
                for ledger in sorted((root/'proposal-ledger').glob('*.json')):
                    q=json.loads(ledger.read_bytes())
                    signatures=Counter()
                    aligned=[]
                    for row in q['proposals']:
                        if not row['native_parse']:
                            aligned.append(None)
                            continue
                        key,components,_=structure(row['slices'].split())
                        normalized=canonical(key) if components else None
                        if normalized is not None:
                            signatures[normalized]+=1
                        aligned.append(normalized)
                    row_signatures[label].append((q['proposals'][0]['target_id'],aligned,
                                                  sum(v-1 for v in signatures.values())))
                    totals['proposals']+=len(q['proposals'])
                    totals['canonical_observed']+=sum(signatures.values())
                    totals['canonical_duplicate_rows']+=sum(v-1 for v in signatures.values())
                    totals['canonical_duplicate_pairs']+=sum(v*(v-1)//2 for v in signatures.values())
                    totals['pools']+=1
                metrics[label]=totals
            block=folder.name.removesuffix(f'-{arm}-generate')
            blocks[block]=metrics
            detail=[]
            for (target,a,r),(paired,b,s) in zip(row_signatures['six'],row_signatures[arm],strict=True):
                assert target==paired
                detail.append(dict(target=target,dup_base=r,dup_trial=s,
                    changed_canonical=sum(x!=y for x,y in zip(a,b,strict=True) if x is not None and y is not None)))
            pool_details[block]=detail
        if blocks:
            result[phase]=blocks
            result[f'{phase}_pools']=pool_details
    (path/'raw/canonical-audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(path.name,{arm:{k:sum(row[k] for rows in result['dev_pools'].values() for row in rows)
                          for k in ('dup_base','dup_trial','changed_canonical')}})


if __name__=='__main__':
    run(Path(sys.argv[1]),sys.argv[2])
