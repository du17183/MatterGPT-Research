"""Seal novel development and formal rosters without using endpoints or timing."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
EXPS = ROOT.parent
Q01 = EXPS/'innovation2-q01-oracle'
REF = ROOT.parents[3]/'slices-inverse-generation'
sys.path.insert(0, str(Q01/'src'))
from seal import URL, convert, eligible, key, table

RNG = 21125031
BLOCKS = ('dev-a','dev-b','dev-c','formal-a','formal-b','formal-c','formal-d','formal-e','formal-f')
SPLIT = {2: 2, 3: 4, 4: 2}


def read(path):
    return json.loads(path.read_bytes())


def exclusions(vocab):
    splits = REF/'recovery_assets/restored/data/splits'
    seen = {key(r['SLICES']) for name in ('train','test','val') for r in table(splits/f'{name}.csv')}
    for path in sorted(EXPS.glob('innovation2-*/config/*.json')):
        if path.parent == ROOT/'config':
            continue
        work = read(path)
        if isinstance(work, list):
            seen.update(key(row['raw']) for row in work
                        if isinstance(row, dict) and isinstance(row.get('raw'), str))
    tokens = {v:k for k,v in vocab.items()}
    train = read(EXPS/'innovation2-q09/data/D20000_reencoding_candidate_rows.json')
    for row in train:
        words = [tokens[token] for token in row['ids']]
        tail = next(i for i, token in enumerate(words) if token.isdecimal())
        seen.add(key(' '.join(words[:tail])))
    return seen


def main():
    config = ROOT/'config'
    vocab = read(EXPS/'innovation2-wave8/config/c2-snapshot.json')['stoi']
    excluded = exclusions(vocab)
    seen = excluded.copy()
    archive = Q01/'data/jarvis-dft-3d-2021.zip'
    with ZipFile(archive) as container, container.open('jdft_3d-8-18-2021.json') as raw:
        records = json.load(raw)
    rng = Random(RNG)
    rng.shuffle(records)
    picked = []
    attempts = Counter()
    for record in records:
        elements = record['atoms']['elements']
        size = len(set(elements))
        if size not in SPLIT or attempts[size]>=12*SPLIT[size]*len(BLOCKS):
            continue
        energy, gap = record['formation_energy_peratom'], record['optb88vdw_bandgap']
        if not (2 <= len(elements) <= 32 and set(elements) <= vocab.keys()
                and isinstance(energy, (float,int)) and -3.5 < energy < .25
                and isinstance(gap, (float,int)) and 0 <= gap <= 6):
            continue
        composition = key(' '.join(elements))
        if composition in seen:
            continue
        seen.add(composition)
        picked.append(record)
        attempts[size] += 1
    by_size = {size:[] for size in SPLIT}
    with ProcessPoolExecutor(max_workers=4) as workers:
        for row in workers.map(convert, picked, chunksize=8):
            if row is None or not eligible(row) or not set(row['raw'].split()) <= vocab.keys():
                continue
            compound = key(row['raw'])
            if compound in excluded:
                continue
            excluded.add(compound)
            size = len(compound)
            by_size[size].append(row)
    assert all(len(by_size[s])>=SPLIT[s]*len(BLOCKS) for s in SPLIT)
    index = {}
    for i, block in enumerate(BLOCKS):
        rows = []
        for size, count in SPLIT.items():
            rows.extend(by_size[size][i*count:(i+1)*count])
        rng.shuffle(rows)
        content = json.dumps(rows,indent=2)+'\n'
        path = config/f'roster-{block}.json'
        if path.exists():
            assert path.read_text()==content
        else:
            path.write_text(content)
        index[block] = dict(count=len(rows), sha256=sha256(path.read_bytes()).hexdigest(),
                            checkpoint=9301+i%3, seed=211602307+503*i)
    receipt=dict(source=URL, source_sha256=sha256(archive.read_bytes()).hexdigest(),
                 shuffle_seed=RNG, analysis_not_used_for_selection=True, rosters=index,
                 excluded_sources=['restored splits','D20000','previous experiment configs'])
    (config/'live-seal.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(len(index),'eight-composition rosters sealed')


if __name__=='__main__':
    main()
