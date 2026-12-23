"""Replay the archived P26/P81 data contract with the authenticated upstream CIFs."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from importlib.metadata import version
from io import BytesIO
import os
import sys
import warnings

import numpy as np
from pymatgen.core import Element, Structure
from pymatgen.symmetry.groups import SpaceGroup

from common import ARCHIVE, ASSETS, EXP, PROJECT, REF, ROOT, TRAIN, csv_rows, formatted, read, save, sha, text_sha

sys.path[:0]=[str(ASSETS/'SLICES-v4.0.2/src'),str(EXP/'innovation2-q08/src')]
from slices.core import SLICES
from slices.utils_wyckoff import get_space_group_num_from_letter_enc
from graphs import graph

VOCAB=ARCHIVE/'P100_node_identity_reference_query/manifests/vocabulary.json'
STOI=read(VOCAB)
ELEMENTS={e.symbol for e in Element}
P26=ARCHIVE/'P26_dataset_reconstruction'
warnings.filterwarnings('ignore')


@lru_cache(maxsize=1)
def encoder():
    return SLICES(graph_method='econnn',relax_model='none')


@lru_cache(maxsize=240)
def system(header):
    sg=get_space_group_num_from_letter_enc(''.join(header))
    return SpaceGroup.from_int_number(sg).crystal_system


def encode(job):
    group,raw=job
    try:
        s=Structure.from_str(raw,fmt='cif')
        assert s.is_ordered and len(s)>0
        engine=encoder()
        atoms,edges,images,sg=engine.structure2crystal_graph_rep(s)
        assert np.all(np.abs(images)<=1)
        body=engine.get_slices_by_strategy(4,[Element.from_Z(int(i)).symbol for i in atoms],edges,images,sg).split()
        assert len(body)<=414 and not {'>','<'}&set(body) and len(atoms)<=20
        pos=next(i for i,w in enumerate(body) if w in ELEMENTS)
        cut=next(i for i,w in enumerate(body) if w.isdecimal())
        ids=[STOI['>'],*(STOI[w] for w in body),STOI['<']]
        roles=[0]*pos+[1]*(cut-pos)+[x for _ in edges for x in (2,3,4)]+[5]
        assert len(roles)==len(ids)-1
        return group,dict(ids=ids,roles=roles,system=system(tuple(body[:pos])),composition=s.composition.reduced_formula,
                          nodes=len(atoms),z0=graph(' '.join(body))['z0'])
    except (ValueError,RuntimeError,LookupError,AssertionError,ArithmeticError,AttributeError,TypeError) as e:
        return group,dict(error=type(e).__name__,message=str(e)[:210])


def anchor_row(group, t, source):
    words=t['SLICES'].split()
    head=next(i for i,w in enumerate(words) if w in ELEMENTS)
    start=next(i for i,w in enumerate(words) if w.isdecimal())
    edges=(len(words)-start)//3
    ids=[STOI['>'],*(STOI[w] for w in words),STOI['<']]
    roles=[0]*head+[1]*(start-head)+[x for _ in range(edges) for x in (2,3,4)]+[5]
    assert len(roles)==len(ids)-1 and text_sha(source['CIF'])==source['CIF_SHA256']
    return dict(group=group,ids=ids,roles=roles,swap=list(range(start,len(words),3)),
                energy=float(t['formation_energy_per_atom']),system=t['crystal_system'],nodes=start-head,
                composition=source['Composition'],cif_sha256=source['CIF_SHA256'])


def compare(reencoded, retained):
    if 'error' in reencoded:
        return dict(disposition='ENCODE_FAILED', error=reencoded['error'])
    if retained is None:
        return dict(disposition='ORIGINAL_ROW_UNKNOWN',count=len(reencoded['ids']),
                    bos=reencoded['ids'][0],eos=reencoded['ids'][-1])
    ri=reencoded['ids']
    ti=retained['ids']
    return dict(disposition='TOKEN_IDS_EXACT' if ri==ti else 'NONEXACT',same_count=len(ri)==len(ti),
                same_bos_eos=(ri[0],ri[-1])==(ti[0],ti[-1]),same_aligned_token_positions=sum(i==j for i,j in zip(ri,ti)),
                same_graph=reencoded['z0']==graph(' '.join(INVERT[i] for i in ti[1:-1]))['z0'])


INVERT={v:k for k,v in STOI.items()}


def tape_bytes(records, lock, certified_path=None):
    n=len(records)
    rng=np.random.default_rng(lock['seed'])
    budget=2000*32
    tape=np.concatenate([rng.permutation(n) for _ in range((budget+n-1)//n)])[:budget].astype(np.int32)
    lengths=np.asarray([len(r['ids'])-1 for r in records],dtype=int)
    swap_deltas=[]
    for item in lock['swaps']:
        a,b=item['position_a'],item['position_b']
        delta=int(lengths[tape[b]]-lengths[tape[a]])
        swap_deltas.append(delta==item['delta_tokens'])
        tape[a],tape[b]=tape[b],tape[a]
    accumulated=int(lengths[tape[:lock['step']*32]].sum())
    sink=BytesIO()
    np.save(sink,tape.reshape(2000,32),allow_pickle=False)
    from hashlib import sha256
    digest=sha256(sink.getvalue()).hexdigest()
    if certified_path is not None and digest==lock['tape_sha256']:
        certified_path.write_bytes(sink.getvalue())
    return dict(tape_sha256=digest,all_logged_swap_length_deltas_match=all(swap_deltas),
                token_budget_at_locked_step=accumulated,locked_budget=lock['effective_tokens'])


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    source=ROOT/'data/mp20-public-train.csv'
    expected=read(TRAIN/'official_MP20_identity.json')['train']
    assert sha(source)==expected['sha256'] and len(STOI)==183
    data=csv_rows(source)
    assert len(data)==expected['rows'] and len({r['material_id'] for r in data})==len(data)
    groups=read(TRAIN/'P81_nested_splits.json')['profiles']['20000']['groups']
    assert len(set(groups))==20000
    wanted=set(groups)
    aliases=[r for r in csv_rows(TRAIN/'source_label_aliases.csv') if r['group_id'] in wanted and r['is_bound_label_source']=='True']
    assert len(aliases)==len({r['group_id'] for r in aliases})==20000
    bound={r['group_id']:r for r in aliases}
    anchors=[g for g in groups if g.startswith('cif_')]
    assert anchors==groups[:1847] and len(anchors)==1847
    historic={r['Group_ID']:r for r in csv_rows(P26/'reports/P26_dataset_A_manifest.csv') if r['Split']=='train'}
    split=csv_rows(REF/'recovery_assets/restored/data/splits/train.csv')
    from_legacy={g:anchor_row(g,split[int(historic[g]['Frozen_Row'])],historic[g]) for g in anchors}
    p79=ARCHIVE/'P79_lora_low_resource_conditional_generation/manifests/D25_rows.json'
    witnessed={r['group']:r for r in read(p79)}
    assert set(witnessed)<=set(anchors)
    jobs=[]
    for group in groups:
        entry=bound[group]
        part,index=entry['source_identity'].rsplit(':',1)
        assert part=='M:train'
        raw=data[int(index)]
        assert (data[int(index)]['material_id'],text_sha(raw['cif']))==(entry['material_id'],entry['cif_sha256'])
        assert all(float(raw[k])==float(entry[k]) for k in ('formation_energy_per_atom','band_gap'))
        if group in from_legacy:
            assert abs(from_legacy[group]['energy']-float(entry['formation_energy_per_atom']))<=1e-10
        else:
            assert group=='P26B_'+text_sha(entry['source_identity'])[:16] and entry['representative']==entry['source_identity']
        jobs.append((group,raw['cif']))
    d1847=[from_legacy[g] for g in anchors]
    lock_small=read(TRAIN/'D1847_training_lock.json')
    anchor_hash=text_sha(formatted(d1847))
    save(ROOT/'raw/anchor-checkpoint.json',dict(historical_lock=lock_small,
         computed_rows_sha256=anchor_hash, computed_tape=tape_bytes(d1847,lock_small),
         exact_known_rows=sum(from_legacy[g]==r for g,r in witnessed.items()),
         exact_known_ids=sum(from_legacy[g]['ids']==r['ids'] for g,r in witnessed.items()),
         known_rows=len(witnessed), verified_public_cif_ids=len(jobs)))
    print('anchors',anchor_hash==lock_small['rows_sha256'],len(witnessed),len(jobs),flush=True)
    recovered={}
    with ProcessPoolExecutor(max_workers=int(os.environ.get('Q09_CPU_WORKERS','12'))) as pool:
        for number,(group,result) in enumerate(pool.map(encode,jobs,chunksize=16),1):
            recovered[group]=result
            if number%2000==0:
                print('re-encoded',number,flush=True)
    result_rows=[]
    records=[]
    for group in groups:
        new=recovered[group]
        prior=from_legacy.get(group)
        entry=bound[group]
        evidence=compare(new,prior)
        result_rows.append(dict(group=group,source_row=entry['source_identity'],material=entry['material_id'],
                                energy=float(entry['formation_energy_per_atom']),band_gap=float(entry['band_gap']),
                                cif_sha256=entry['cif_sha256'], reencoded=new, check=evidence))
        if prior:
            records.append(prior)
        elif 'error' not in new:
            records.append(dict(group=group,ids=new['ids'],roles=new['roles'],swap=[],energy=float(entry['formation_energy_per_atom']),
                                system=new['system'],length=len(new['ids']),nodes=new['nodes'],composition=new['composition']))
    lock=read(TRAIN/'D20000_training_lock.json')
    shape=ROOT/'data/D20000_reencoding_candidate_rows.json'
    save(shape,records)
    computed_sha=sha(shape)
    exact=computed_sha==lock['rows_sha256']
    tape=tape_bytes(records,lock) if len(records)==20000 else None
    save(ROOT/'raw/recovery.json',dict(official_source=expected, encoder_commit='94ef8e079b69c37138159805e3c701b8df87a5d7',
          runtime={k:version(k) for k in ('pymatgen','numpy','scipy','networkx','spglib')}, vocabulary_sha256=sha(VOCAB),
          bos=STOI['>'],eos=STOI['<'],source_identity_and_label_matches=len(jobs),q09_anchor_rows=read(ROOT/'raw/anchor-checkpoint.json'),
          total_public_cif_reencoded=sum('error' not in v for v in recovered.values()),
          anchor_reencoding_dispositions=Counter(r['check']['disposition'] for r in result_rows[:1847]),
          anchor_reencoding_same_graph=sum(r['check'].get('same_graph',False) for r in result_rows[:1847]),
          anchor_reencoding_same_count=sum(r['check'].get('same_count',False) for r in result_rows[:1847]),
          recovered_candidate_rows=len(records), candidate_rows_sha256=computed_sha, full_ledger_sha_matches=exact,
          tape=tape, original_lock=lock, exact_history_rows=20000 if exact else (1847 if anchor_hash==lock_small['rows_sha256'] else sum(from_legacy[g]==r for g,r in witnessed.items())),
          rows=result_rows))
    print('D20000 authenticated',exact,'rows',len(records),'re-encode failures',Counter(v['error'] for v in recovered.values() if 'error' in v),flush=True)


if __name__=='__main__':
    main()
