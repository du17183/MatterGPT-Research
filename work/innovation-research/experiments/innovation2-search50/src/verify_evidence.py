"""Verify registry coverage, measured cap, paired identity, and matching P96 samples."""
from argparse import ArgumentParser
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re


def check_budget(path):
    count=Counter()
    with (path/'metrics.csv').open() as f:
        for r in csv.DictReader(f):
            assert 0<int(r['requests']) and int(r['peak_allocated_kv_bytes'])<=int(r['budget_mib'])*2**20
            key=f"{int(r['pool']):02d}-{r['workload']}-{r['budget_mib']}-{r['repeat']}"
            d=json.loads((path/f"{key}-{r['mode']}.json").read_bytes())
            dd=json.loads((path/f"{key}-dense.json").read_bytes())
            assert len(d)==len(dd)==int(r['requests'])
            keys=("id","rng_sha256","status","output_sha256")
            actual=sum(all(a[k]==b[k] for k in keys) for a,b in zip(d,dd,strict=True))
            assert actual==int(r['paired_equal'])
            assert sum(a['native'] for a in d)==int(r['native'])
            assert all(sha256(a['slices'].encode()).hexdigest()==a['output_sha256'] for a in d)
            count[r['mode']]+=len(d)
    return dict(count)


def main():
    p=ArgumentParser()
    p.add_argument('root',type=Path)
    a=p.parse_args()
    e=a.root
    src=e/'config'
    latest=e/'raw'
    with (src/'candidates.tsv').open() as f:
        items=list(csv.DictReader(f,delimiter='\t'))
    with (src/'assessment.tsv').open() as f:
        assessed=list(csv.DictReader(f,delimiter='\t'))
    assert [int(r['id']) for r in items]==[int(r['id']) for r in assessed]==list(range(1,51))
    assert all(r['reference'].startswith('https://') for r in items)
    assert all((e/r['evidence']).exists() for r in assessed)
    cap={d.name:check_budget(d) for d in sorted(latest.glob('007-reserve-*-inference')) if (d/'scope.json').is_file()}
    r=json.loads((e/'reports/aggregate_evidence.json').read_bytes())
    assert all(x['matched_input_and_composition'] and x['paired_terminal'] for x in r['p96'])
    start=latest/'007-reserve-memory-inference'
    for path in (latest/'007-p96-audit').glob('dense*.json'):
        for q in json.loads(path.read_bytes()):
            n,j=map(int,re.fullmatch(r'CAP-(\d+)-(\d+)',q['request_id']).groups())
            slot=json.loads((start/f'{n:02d}-late-320-0-dense.json').read_bytes())[j]
            assert q['output_sha256']==slot['output_sha256'] and q['rng_sha256']==slot['rng_sha256']
    for rec in latest.glob('007-p96-audit/*/run-*/receipt.json'):
        row=json.loads(rec.read_bytes())['result']
        if row['cif']:
            cif=Path(row['cif'])
            if not cif.is_file():
                cif=rec.parent/'p96'/'structures'/cif.name
            assert sha256(cif.read_bytes()).hexdigest()==row['cif_sha256']
    info=dict(candidate_registry=len(items),states=Counter(r['state'] for r in assessed),
              cap_runs=cap,paired_p96=len(r['p96']))
    (e/'reports/verification.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(info,ensure_ascii=False))


if __name__=='__main__':
    main()
