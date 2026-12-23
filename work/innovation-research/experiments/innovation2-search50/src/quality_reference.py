"""Structure-verified endpoint audit and a coverage probe for the restored reference."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
import warnings

import numpy as np
from pymatgen.analysis.bond_valence import BVAnalyzer
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Composition, Structure
from scipy.spatial.distance import cdist
from scipy.stats import wasserstein_distance

from graph_and_decode_probes import write


def comp_key(comp):
    return tuple(sorted(comp.reduced_composition.as_dict().items()))


def distances(s):
    return [
        np.sort([d.nn_distance for d in n])[:8] for n in s.get_all_neighbors(7)]


def descriptor(s):
    profiles=np.zeros((len(s),8))
    for i,d in enumerate(distances(s)):
        profiles[i,:min(8,len(d))]=d
    return np.quantile(profiles,[0,.25,.5,.75,1.],axis=0).ravel()


def local_transport(a,b):
    return float(np.mean([wasserstein_distance(x,y) for x,y in zip(a.reshape(5,8).T,b.reshape(5,8).T)]))


def fit(matcher,a,b):
    return matcher.fit(a,b) and matcher.fit(b,a)


def search(matcher,s,neighbors,order,early=False):
    first_start=perf_counter()
    matches=[]
    n=0
    for q in order:
        idx,other,_,_=neighbors[q]
        n+=1
        if fit(matcher,s,other):
            matches.append(idx)
            if early:
                break
    return matches,n,perf_counter()-first_start


def main():
    p=ArgumentParser()
    for arg in ('ref','roster','generated','reconstruction','output'):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    warnings.filterwarnings('ignore',category=FutureWarning)
    warnings.filterwarnings('ignore',message='Issues encountered while parsing CIF')
    reference=defaultdict(list)
    bad=[]
    for idx,item in enumerate(json.loads(a.ref.read_bytes())):
        try:
            s=Structure.from_str(item['cif'],fmt='cif')
            reference[comp_key(s.composition)].append((idx,s,item.get("formation_energy_per_atom"),None))
        except (ValueError,TypeError) as exc:
            bad.append([idx,str(exc)])
    matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,attempt_supercell=False)
    all_receipts={json.loads(p.read_bytes())['case']:p for p in a.reconstruction.glob("pool*/draw*/receipt.json")}
    roster=json.loads(a.roster.read_bytes())
    targets={r["structure_group"]:r for r in roster}
    covered_energy=set()
    ref_coverage=[]
    processed=[]
    endpoint_rows=[]
    order_stats=[]
    bv=[]
    shapes=defaultdict(list)
    for file in sorted(a.generated.glob('pool_*.json')):
        selected_path=a.reconstruction/file.stem/'pipeline_result.json'
        selected=set(sum([r["selected_ids"] for r in json.loads(selected_path.read_bytes())['pools']],[]))
        for row in json.loads(file.read_bytes())['requests']:
            cid=row['request_id']
            tid=row['target_id']
            base=dict(case=cid,target=tid,generated=row['status'],native=row['native_parse'],d4_selected=cid in selected)
            s_el=Composition({x.split(':')[0]:float(x.split(':')[1]) for x in row['target_composition'].split()})
            elemental={str(x) for x in s_el.elements}
            key=comp_key(s_el)
            refs=reference.get(key,[])
            if tid not in covered_energy:
                covered_energy.add(tid)
                phases=[(k,xx) for k,xx in reference.items() if {e for e,_ in k}<=elemental]
                energy=[(k,i,e) for k,xx in phases for i,_,e,_ in xx if e is not None]
                elemental_refs={k[0][0] for k,_,e in energy if len(k)==1 and abs(e)<1e-5}
                ref_coverage.append(dict(target=tid,composition=s_el.reduced_formula,matched_formula=len(refs),
                                         phase_formulas=len(phases),energy_entries=len(energy),elements=len(elemental),
                                         compatible_elemental_zero_refs=len(elemental_refs),
                                         generated_with_compatible_total_energy=0))
            path=all_receipts.get(cid)
            if path is None:
                processed.append(dict(**base,terminal='NATIVE_REJECT' if not row['native_parse'] else 'MISSING_RECEIPT'))
                continue
            r=json.loads(path.read_bytes())['result']
            label=r['status']
            endpoint=r.get('cif')
            before_path=path.parent/'before_relax.json'
            if not (label=='UNIQUE_CIF' and endpoint and before_path.exists() and Path(endpoint).is_file()):
                processed.append(dict(**base,terminal=label))
                continue
            before=Structure.from_dict(json.loads(before_path.read_bytes()))
            after=Structure.from_file(endpoint)
            if comp_key(after.composition)!=key or comp_key(before.composition)!=key:
                processed.append(dict(**base,terminal='COMPOSITION_MISMATCH'))
                continue
            if tid not in shapes:
                shapes[tid]=[]
            z=descriptor(after)
            prior=shapes[tid]
            duplicate=next((name for name,v,_ in prior if fit(matcher,after,v)),None)
            if not duplicate:
                prior.append((cid,after,z))
            out=dict(**base,terminal='MATCHING_COMPOSITION_CIF',same_pool_duplicate=duplicate or '')
            if not refs:
                processed.append(dict(**out,pair_transition='REFERENCE_COMPOSITION_MISSING'))
            else:
                saved=[]
                for stage,s in (('before',before),('after',after)):
                    desc=descriptor(s)
                    profiles=np.asarray([descriptor(v) for _,v,_,_ in refs])
                    order=list(np.argsort(cdist(desc[None],profiles)[0],kind='stable'))
                    dist=min(local_transport(desc,v) for v in profiles)
                    raw=list(range(len(refs)))
                    canonical,n0,t0=search(matcher,s,refs,raw,early=True)
                    matches,n1,t1=search(matcher,s,refs,order,early=True)
                    if bool(canonical)!=bool(matches):
                        raise AssertionError(f'{cid}: order changed existence')
                    shortlist,n2,t2=search(matcher,s,refs,order[:3],early=True)
                    order_stats.append(dict(case=cid,stage=stage,reference=len(refs),exact_match=bool(canonical),
                                            baseline_comparisons=n0,ordered_comparisons=n1,top3_comparisons=n2,
                                            top3_missed=bool(canonical and not shortlist),baseline_s=t0,ordered_s=t1,
                                            local_radial_wasserstein=dist))
                    saved.append('MATCH' if canonical else 'NO_MATCH')
                processed.append(dict(**out,pair_transition='→'.join(saved)))
                endpoint_rows.append(dict(case=cid,target=tid,reference=len(refs),before=saved[0],after=saved[1],
                                          added_by_before_only_rule=saved==['NO_MATCH','MATCH'],
                                          lost_by_before_only_rule=saved==['MATCH','NO_MATCH'],
                                          d4_selected=cid in selected,duplicates=bool(duplicate)))
            try:
                val=BVAnalyzer().get_valences(after)
                bv.append(dict(case=cid,target=tid,assigned=True,min_dist=float(min(v for n in distances(after) for v in n)),
                               signed_valences=' '.join(map(str,val))))
            except (ValueError,KeyError) as exc:
                bv.append(dict(case=cid,target=tid,assigned=False,detail=str(exc)))
    write(a.output/'021-030_reference_coverage.csv',ref_coverage)
    write(a.output/'029_bond_valence.csv',bv)
    write(a.output/'031-037_novelty_transitions.csv',endpoint_rows)
    write(a.output/'033-035_reference_search.csv',order_stats)
    write(a.output/'050_terminal_ledger.csv',processed)
    (a.output/'scope.json').write_text(json.dumps(dict(reference_file=str(a.ref.name),reference_sha256=sha256(a.ref.read_bytes()).hexdigest(),
        reference_count=sum(map(len,reference.values())),reference_issues=bad,reference_comp_groups=len(reference),
        input_requests=len(processed),stages=dict(Counter(x['terminal'] for x in processed)),
        transitions=dict(Counter(x.get('pair_transition','EXCLUDED') for x in processed)),
        reference_scope='local verified CIF subset, not full Alex-20 or external dated reference',
        energy_scope='published formation energies used for phase coverage audit only',
        descriptor='nearest periodic distance quantiles and 1D Wasserstein; neither named PDD nor SOAP/REMatch replications',
        novelty_scope='strict element- and composition-preserving bidirectional structural matcher'),indent=2)+'\n')


if __name__=='__main__':
    main()
