"""Compare quality-gated diversity policies on the same labelled local endpoints."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path

import numpy as np
from pymatgen.core import Structure
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer

from graph_and_decode_probes import write


def cdf_quantile(ordered,k):
    return ordered[max(0,min(len(ordered)-1,k))]


def main():
    p=ArgumentParser()
    for s in ('pipeline','proxies','output'):
        p.add_argument(s,type=Path)
    a=p.parse_args()
    a.output.mkdir(parents=True)
    rng=np.random.default_rng(48096382)
    proxy={r['case']:r for r in csv.DictReader(a.proxies.open())}
    metrics=[]
    for folder in sorted(a.pipeline.glob('pool*')):
        meta=json.loads((folder/'pools.json').read_bytes())[0]
        z=np.load(folder/'fingerprints.npz',allow_pickle=False)
        index={str(id):i for i,id in enumerate(z['structure_sha'])}
        all_rows=[]
        for r in meta['rows']:
            if not (r['id'] in proxy and r['valid']):
                continue
            px=proxy[r['id']]
            h=r['geom_sha']
            if h not in index:
                continue
            j=index[h]
            vec=np.concatenate((z["rdf"][j],z["angles"][j]))
            vec=vec/max(1e-12,np.linalg.norm(vec))
            crystal=Structure.from_file(r['cif'])
            spg=SpacegroupAnalyzer(crystal,symprec=.05).get_space_group_number()
            all_rows.append(dict(case=r['id'],vector=vec,spacegroup=spg,
                near=px['both_proxy_in_012']=='True',rank_gap=max(float(px['p0_gap_to_sample_best']),float(px['alignn_gap_to_sample_best'])),
                selected=bool(px['d4_selected']=='True'),referenced=px['nova'],duplicate=px['prior_same']=='True'))
        if not all_rows:
            continue
        d4=[x for x in all_rows if x['selected']]
        ordered=sorted([x for x in all_rows if not x['duplicate']],key=lambda q:q['rank_gap'])
        guard=[x for x in ordered if x['near']]
        diverse=[]
        for _ in range(min(3,len(guard))):
            try_rows=[x for x in guard if all(x["case"]!=y["case"] for y in diverse)]
            if diverse:
                chosen=max(try_rows,key=lambda x:min(np.linalg.norm(x['vector']-y['vector']) for y in diverse))
            else:
                chosen=try_rows[0]
            diverse.append(chosen)
        count={}
        for row in ordered:
            count[row['spacegroup']]=count.get(row['spacegroup'],0)+1
        stratified=sorted(ordered,key=lambda x:(count[x['spacegroup']],x['rank_gap']))
        seen=set()
        strata=[]
        for x in stratified:
            if x['spacegroup'] not in seen:
                seen.add(x['spacegroup'])
                strata.append(x)
            if len(strata)==3:
                break
        k=min(3,len(ordered))
        uniform=sorted(len({ordered[i]['spacegroup'] for i in rng.choice(len(ordered),size=k,replace=False)}) for _ in range(1000))
        for label,pick in (("D4",d4),("proxy_top3",ordered[:3]),("proxy_maxmin",diverse),("spacegroup_stratified",strata)):
            metrics.append(dict(pool=folder.name,policy=label,usable=len(all_rows),picked=len(pick),proxy_window=len(guard),
                n_spacegroup=len({x['spacegroup'] for x in pick}),uniform_spacegroup_median=cdf_quantile(uniform,500),
                reported_local_no_match=sum(x['referenced'].endswith('→NO_MATCH') for x in pick),
                compatible_DFT_labels=0,picks=" ".join(x['case'] for x in pick)))
    write(a.output/"038-039_surface.csv",metrics)
    (a.output/"scope.json").write_text(json.dumps(dict(p96_endpoints="existing C2 outputs",
         spacegroups="computed from CIF with spglib through pymatgen, symprec=.05 Angstrom",
         novelty="same local reference subset for all arms, 0 compatible DFT labels",
         scope="D4/quality/coverage replay only. Space group grouping gives coverage, not exact crystallographic prototype labels."
         ),indent=2)+"\n")


if __name__=='__main__':
    main()
