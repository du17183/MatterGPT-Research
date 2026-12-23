"""Test-time atom-declaration permutations with exact edge-index transport."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
EXPS = ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave1/src'))
from orbit_kernel import (choose_permutations, edges_only, normalize_opening, site_block, structure, transport)
sys.path.insert(0,str(EXPS/'innovation2-cross-domain/src'))
from screen import Grammar, Masks, Q01, c2_check, read, snapshot


def main():
    grammar=Grammar(read(snapshot)['stoi'])
    masks=Masks(grammar)
    aggregate=Counter()
    per_pool=[]
    for path in sorted((Q01/'raw').glob('block-*/pool_*/queue.json')):
        queue=read(path)
        assert len(queue)==6
        raw=queue[0]['slices'].split()
        header,_=edges_only(raw)
        _,species=site_block(header,grammar)
        orders=choose_permutations(species)
        pool=Counter(candidates=len(queue), distinct_nonidentity_prompts=len(orders))
        for row in queue:
            old=row['slices'].split()
            key, components, rank=structure(old)
            for order in orders:
                changed=transport(old,grammar,order)
                restored=transport(changed,grammar,order,unpermute=True)
                assert restored==old
                _, n_components,new_rank=structure(changed)
                assert (components,rank)==(n_components,new_rank)
                revised=normalize_opening(changed,grammar)
                bh,_=edges_only(revised)
                # Lexical replay verifies all free positions and original stop semantics.
                assert c2_check(revised,bh+['0'],grammar,masks)
                pool['roundtrip_graph_checks']+=1
                pool['lexical_replays']+=1
        aggregate.update(pool)
        per_pool.append(dict(target=queue[0]['target_id'],orders=orders,**pool))
    assert aggregate['candidates']==384 and len(per_pool)==64
    (ROOT/'raw/orbit-contract.json').write_text(json.dumps(dict(totals=aggregate,rows=per_pool),indent=2)+'\n')
    print(dict(aggregate))


if __name__=='__main__':
    main()
