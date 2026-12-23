from collections import Counter, defaultdict
from functools import lru_cache
from math import gcd, log2
import sys

import numpy as np
from pymatgen.core import Composition, Element

from q08_common import ARCHIVE, EXPERIMENTS, RESTORED, csv_rows, key

sys.path[:0] = [str(EXPERIMENTS/'innovation2-routing-ablation/src'),
                str(EXPERIMENTS/'innovation2-routing-diverse-select/src')]
from canonical_voltage import canonical
from pool_selection import structure

ELEMENTS={e.symbol for e in Element}
SYSTEMS=('triclinic','monoclinic','orthorhombic','tetragonal','trigonal','hexagonal','cubic')


@lru_cache(maxsize=7500)
def graph(text):
    words=tuple(text.split())
    indexed, components, rank=structure(words)
    if not components:
        return None
    head, edges=indexed
    begin=next(i for i,v in enumerate(head) if v in ELEMENTS)
    symbols=head[begin:]
    assert all(x in ELEMENTS for x in symbols)
    counts=tuple(sorted(Counter(symbols).items()))
    factor=gcd(*(v for _,v in counts))
    return dict(z0=key(canonical(indexed)), counts=counts, elements=tuple(k for k,_ in counts),
                formula=tuple((k,v//factor) for k,v in counts), n=len(symbols),
                components=components, rank=rank, header=head[:begin], symbols=symbols, edges=edges,
                indexed=key(indexed), sequence=key(words))


def graph_features(shape):
    n=shape['n']
    neighbors=[Counter() for _ in range(n)]
    loops=np.zeros(n,dtype=int)
    for a,b,_ in shape['edges']:
        neighbors[a][b]+=1
        neighbors[b][a]+=1
        if a==b:
            loops[a]+=1
    m=len(shape['edges'])
    degree=np.asarray([sum(u.values()) for u in neighbors])
    distinct=np.asarray([len(set(v)-{a}) for a,v in enumerate(neighbors)])
    same=sum(shape['symbols'][a]==shape['symbols'][b] for a,b,_ in shape['edges'])
    parallel=m-len({(a,b) for a,b,_ in shape['edges']})
    summary=np.asarray([log2(n),m/n,shape['components']/n,shape['rank'],loops.sum()/m,
                        same/m,parallel/m,degree.std(),distinct.mean(),distinct.std(),
                        *np.clip(np.bincount(np.minimum(degree,16),minlength=17)/n,0,1),
                        *np.clip(np.bincount(np.minimum(distinct,10),minlength=11)/n,0,1)])
    z1=(int(np.searchsorted([2,4,8],n,side='left')),int(np.searchsorted([2,4,6,9],m/n)),
        int(loops.sum()>0),int(parallel>0),int(shape['rank']==3 and shape['components']==1))
    first=[(int(degree[i]),int(distinct[i]),int(loops[i])) for i in range(n)]
    codes=[key(x) for x in first]
    fingerprint=np.zeros(128)
    for round_ in range(3):
        for code in codes:
            fingerprint[int(code[:8],16)%len(fingerprint)]+=1/(3*n)
        codes=[key((round_,codes[i],tuple(sorted((codes[j],int(k),shape['symbols'][j]==shape['symbols'][i])
                      for j,k in neighbors[i].items())))) for i in range(n)]
    return z1, summary, fingerprint


def historic_data():
    paths=dict(old=RESTORED/'data/raw/train_data.csv', engineering=RESTORED/'data/splits/train.csv',
       lineage=ARCHIVE/'P26_dataset_reconstruction/reports/P26_dataset_A_manifest.csv',
       exposure=ARCHIVE/'P81_supervised_data_scaling/manifests/initialization_exposure.csv')
    data=csv_rows(paths['engineering'])
    exposure={r['group']:r['reason'] for r in csv_rows(paths['exposure'])}
    lineage={int(r['Frozen_Row']):r for r in csv_rows(paths['lineage']) if r['Split']=='train'}
    assert set(exposure)=={q['Group_ID'] for q in lineage.values()} and len(data)==len(lineage)==1903
    confirmed=[]
    for i,row in enumerate(data):
        row=make_training(row)
        record=lineage[i]
        assert row['shape'] is not None
        expected=tuple(sorted((e,int(n)) for e,n in Composition(record['Composition']).get_el_amt_dict().items()))
        assert row['shape']['formula']==reduced(expected)
        assert row['gap']==float(record['Band_Gap_eV']) and row['phase']==record['Crystal_System']
        confirmed.append(dict(row,group=record['Group_ID'],anchor_ok=exposure[record['Group_ID']]=='STRUCTURE_CONTRACT_PASS_LEGACY_SNAPSHOT'))
    assert sum(x['anchor_ok'] for x in confirmed)==1847
    return paths, [make_training(row) for row in csv_rows(paths['old'])], confirmed


def reduced(counts):
    scale=gcd(*(v for _,v in counts))
    return tuple((k,v//scale) for k,v in counts)


def make_training(row):
    text=row['SLICES']
    return dict(text=text, shape=graph(text), energy=float(row['formation_energy_per_atom']),
                gap=float(row['band_gap']),phase=row['crystal_system'])


def condition_neighbors(request, bank, limit=48):
    target=set(request['elements'])
    same_phase=[(i,r) for i,r in enumerate(bank) if r['phase']==request['phase']]
    assert same_phase
    def order(item):
        i,r=item
        elements=set(r['shape']['elements'])
        return (1-len(elements&target)/len(elements|target)
                + 0.5*abs(len(elements)-len(target))
                + abs(r['energy']-request['energy'])/.35, i)
    return [i for i,_ in sorted(same_phase,key=order)[:limit]]


def q01_panels():
    from upper import observation_records, q01
    for panel in q01():
        valid,pairs,subsets,reconstructed=observation_records(panel)
        yield dict(target=panel.target['structure_group'], elements=tuple(panel.target['composition'].split()),
                   energy=panel.target['property'], phase=panel.target['phase'], rows=panel.rows,
                   shapes=[graph(x['slices']) for x in panel.rows], valid=valid, pairs=pairs,
                   subsets=subsets, recon=reconstructed)
