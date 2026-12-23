"""Freeze the published DFT reference; audit coverage and replay joint proxy rankings."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
from pymatgen.core import Composition
from scipy.stats import kendalltau

from graph_and_decode_probes import write


def from_target(s):
    return Composition({pair.split(':')[0]:float(pair.split(':')[1]) for pair in s.split()})


def hull_probe(path,roster,output):
    by_elements=defaultdict(list)
    n=0
    with gzip.open(path,'rt') as f:
        for row in csv.DictReader(f):
            n+=1
            if not row['formation_energy_per_atom']:
                continue
            comp=Composition(row['formula'])
            if len(comp)>4:
                continue
            by_elements[frozenset(str(e) for e in comp.elements)].append((comp,row))
    out=[]
    phases=[]
    for (_,target) in roster.items():
        comp=from_target(target['composition'])
        elements=frozenset(map(str,comp.elements))
        terms=[(c,r) for k,values in by_elements.items() if k<=elements for c,r in values]
        refs=[PDEntry(c,c.num_atoms*float(r['formation_energy_per_atom']),name=r['material_id']) for c,r in terms]
        elemental=set.union(set(),*(set(map(str,c.elements)) for c,r in terms if len(c)==1))
        if elemental==elements:
            pd=PhaseDiagram(refs)
            hull=pd.get_hull_energy_per_atom(comp)
            dec=pd.get_decomposition(comp)
            exact=[(e,c,r) for e,(c,r) in zip(refs,terms,strict=True) if c.reduced_composition==comp.reduced_composition]
            for entry,amt in dec.items():
                phases.append(dict(target=target["structure_group"],formula=entry.composition.reduced_formula,material_id=entry.name,
                                   phase_amount=amt,formation_energy_per_atom=entry.energy_per_atom,hull=hull))
            differences=[abs(pd.get_e_above_hull(e)-float(r['energy_above_hull'])) for e,c,r in exact if r['energy_above_hull']]
        else:
            hull=None
            exact=[]
            differences=[]
        out.append(dict(target=target['structure_group'],formula=comp.reduced_formula,reference_entries=len(refs),
             elemental_references=len(elemental),elements=len(elements),same_composition_DFT_entries=len(exact),
             reference_hull_formation_eV_atom=hull,known_hull_gap_max_abs_discrepancy=max(differences,default=None),
             generated_candidates_with_compatible_energy=0))
    write(output/'021_external_fixed_reference_hull.csv',out)
    write(output/'022_competing_phases.csv',phases)
    return n


def read_jsonl(path):
    return {r['cif_sha256']:r for l in path.read_text().splitlines() if l for r in [json.loads(l)]}


def proxy_probe(recon,labels,output):
    labels={r['case']:r for r in csv.DictReader(labels.open())}
    rows=[]
    plans=[]
    for folder in sorted(recon.glob('pool*')):
        a=read_jsonl(folder/'evaluation/work/p0/predictions.jsonl')
        b=read_jsonl(folder/'evaluation/work/alignn/predictions.jsonl')
        local=[]
        for f in sorted(folder.glob('draw*/receipt.json')):
            r=json.loads(f.read_bytes())
            cif=r['result']['cif_sha256']
            if cif not in a or cif not in b or a[cif]['P0'] is None or b[cif]['eform'] is None:
                continue
            if a[cif]['structure_sha256']!=b[cif]['structure_sha256']:
                raise AssertionError('mismatched structure identity behind same CIF')
            term=labels[r['case']]
            local.append(dict(pool=folder.name,case=r['case'],cif_sha256=cif,p0_eV_atom=a[cif]['P0'],
                              alignn_eV_atom=b[cif]['eform'],relative_disagreement=0.,
                              nova=term.get('pair_transition',''),
                              d4_selected=term['d4_selected']=='True',prior_same=bool(term.get('same_pool_duplicate',''))))
        if not local:
            continue
        pmin=min(x['p0_eV_atom'] for x in local)
        amin=min(x['alignn_eV_atom'] for x in local)
        for x in local:
            x['p0_gap_to_sample_best']=x['p0_eV_atom']-pmin
            x['alignn_gap_to_sample_best']=x['alignn_eV_atom']-amin
            x['relative_disagreement']=abs(x['p0_gap_to_sample_best']-x['alignn_gap_to_sample_best'])
            x['both_proxy_in_012']=max(x['p0_gap_to_sample_best'],x['alignn_gap_to_sample_best'])<=.12
        pools={'d4':[x for x in local if x['d4_selected']],
               'p0':sorted(local,key=lambda x:x['p0_gap_to_sample_best'])[:3],
               'alignn':sorted(local,key=lambda x:x['alignn_gap_to_sample_best'])[:3],
               'near_both_by_worst_gap':sorted(local,key=lambda x:max(x['p0_gap_to_sample_best'],x['alignn_gap_to_sample_best']))[:3],
               'review_disagreement':sorted(local,key=lambda x:-x['relative_disagreement'])[:3]}
        tau=kendalltau([x['p0_eV_atom'] for x in local],[x['alignn_eV_atom'] for x in local]).statistic if len(local)>1 else None
        for mode,pick in pools.items():
            plans.append(dict(pool=folder.name,method=mode,available=len(local),select_n=len(pick),rank_tau=tau,
                              both_proxy_in_012=sum(x['both_proxy_in_012'] for x in pick),
                              novel_local_after=sum(x['nova'].endswith('→NO_MATCH') for x in pick),
                              dft_validated=0,picks=' '.join(x['case'] for x in pick)))
        rows.extend(local)
    write(output/'024-025_proxy_disagreement.csv',rows)
    write(output/'026-038-049_selection_replay.csv',plans)
    return len(rows)


if __name__=='__main__':
    p=ArgumentParser()
    for n in ('energy','dev','reserve','recon','terminal','output'):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    a.output.mkdir(parents=True)
    roster={r['structure_group']:r for f in (a.dev,a.reserve) for r in json.loads(f.read_bytes())}
    n=hull_probe(a.energy,roster,a.output)
    m=proxy_probe(a.recon,a.terminal,a.output)
    (a.output/'scope.json').write_text(json.dumps(dict(published_reference='Matbench Discovery Figshare file 49083124, MP 2023-01-10 energies',
        digest=sha256(a.energy.read_bytes()).hexdigest(),reference_rows=n,target_compositions=len(roster),two_proxy_records=m,
        labels='existing published entries only. Zero compatible candidate DFT energies in this comparison',
        proxy='two SHA-matched ML proxy outputs and a context-specific shortlist replay; gap to best generated sample is not hull.'
        ),indent=2)+'\n')
