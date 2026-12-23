"""Mirror the archived lexical gate and identify what the locks can authenticate."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import os
import sys

import numpy as np

from common import EXP, ROOT, TRAIN, formatted, read, save, text_sha
from recovery import INVERT, STOI, tape_bytes

sys.path.insert(0,str(EXP/'innovation2-eos-equivalence/src'))
from upper import Grammar, Masks, Prefix, snapshot

G=Grammar(read(snapshot)['stoi'])
MASK=Masks(G)
assert G.stoi==STOI


def lexical(row):
    ids=row['ids']
    if not (ids[0]==STOI['>'] and ids[-1]==STOI['<'] and len(ids)-1<=415 and len(ids)>2):
        return row['group'],-1
    state=Prefix(G)
    for i,x in enumerate(ids[1:]):
        if x not in MASK.allowed_ids(state,415-i):
            return row['group'],i
        state.append(INVERT[x])
    return row['group'],None if state.phase=='ended' else len(ids)


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    original=read(ROOT/'raw/recovery.json')
    candidate=read(ROOT/'data/D20000_reencoding_candidate_rows.json')
    profile=read(TRAIN/'P81_nested_splits.json')['profiles']
    sizes={}
    for n in (1847,5000,10000,20000):
        r=candidate[:n]
        target=profile[str(n)]
        lock=read(TRAIN/f'D{n}_training_lock.json')
        order=[x['group'] for x in r]
        assert order==target['groups']
        quantiles={k:[float(j) for j in np.quantile([fn(x) for x in r],[0,.25,.5,.75,1])]
                   for k,fn in [('token_quantiles',lambda x: len(x['ids'])-1),('nodes_quantiles',lambda x:x['nodes']),
                                ('energy_quantiles',lambda x:x['energy'])]}
        matches={k:quantiles[k]==target[k] for k in quantiles}
        tape_path=ROOT/'data/D20000_certified_tape.npy' if n==20000 else None
        value=tape_bytes(r,lock,tape_path)
        size_sha=text_sha(formatted(r))
        if n==1847 and size_sha==lock['rows_sha256']:
            save(ROOT/'data/D1847_certified_rows.json',r)
        sizes[n]=dict(selected_order_matches=True,rows_sha256=size_sha,exact_rows_sha256=lock['rows_sha256'],
                      rows_equal=size_sha==lock['rows_sha256'],tape=value,tape_equal=value['tape_sha256']==lock['tape_sha256'],
                      counts_from_candidate=quantiles,quantiles_match=matches)
    with ProcessPoolExecutor(max_workers=int(os.environ.get('Q09_CPU_WORKERS','12'))) as worker:
        mismatches={g:i for g,i in worker.map(lexical,candidate,chunksize=128) if i is not None}
    keys={r['group']:r['reencoded']['z0'] for r in original['rows'] if 'z0' in r['reencoded']}
    group_hist={str(n):dict(sorted(Counter(Counter(keys[x['group']] for x in candidate[:n]).values()).items()))
                for n in (1847,20000)}
    save(ROOT/'raw/token_audit.json',dict(prefix_sizes=sizes,grammar_pass=len(candidate)-len(mismatches),grammar_mismatches=mismatches,
         candidate_normalized_key_frequency_histogram=group_hist,
         lexical_rows=len(candidate),lexical_decisions=sum(len(row['ids'])-1 for row in candidate)))
    print('C2 replay',len(candidate)-len(mismatches),'/',len(candidate),'mismatches',len(mismatches),flush=True)


if __name__=='__main__':
    main()
