"""Reuse Q08 labels and audit their relation to frozen per-pair and triad outcomes."""
from collections import Counter, defaultdict
from itertools import combinations
import sys

import numpy as np

from common import EXP, Q07, Q08, ROOT, read, save, sha

sys.path[:0]=[str(Q08/'src'),str(EXP/'innovation2-eos-equivalence/src')]
from graphs import condition_neighbors, graph, historic_data, q01_panels
from modes import Modes, top3
from upper import observation_records, q07

NAMES=('Z0_key','Z1','Z2','Z3_proxy')


def quantiles(values):
    return dict(n=len(values),p05=None,p25=None,p50=None,p75=None,p95=None) if not values else dict(
        n=len(values),**dict(zip(('p05','p25','p50','p75','p95'),np.quantile(values,[.05,.25,.5,.75,.95]).tolist())))


def q07_records(phase):
    config=read(Q07/'config'/f'{phase}.json')
    entries={(t['structure_group']):(group,i) for group in config['cohorts']
             for i,t in enumerate(read(Q07/'config'/f'roster-{group}.json'))}
    for p in q07(phase):
        target=p.target['structure_group']
        block,index=entries[target]
        directory=Q07/'raw/pool-audit'/f'{phase}-{block}-g0-{index:03d}'
        valid,pairs,subsets,_=observation_records(p)
        path=directory/'six/pools.json'
        if path.is_file():
            full,=read(path)
            endings=full['rows']
            assert [r['request_id'] for r in p.rows]==[r['id'] for r in endings]
            assert all(endings[j]['valid']==v for j,v in valid.items())
            classes={i:r['e3'] for i,r in enumerate(endings) if r['valid']}
            distances={ij:full['distance'][ij[0]][ij[1]] for ij in combinations(range(6),2)}
        else:
            assert not any(valid.values()) and read(directory/'summary.json')['full']['reasonable']==0
            classes,distances={},{}
        yield dict(target=target,phase=p.target['phase'],elements=tuple(p.target['composition'].split()),
                   energy=p.target['property'], shapes=[graph(r['slices']) for r in p.rows],
                   pairs=pairs,subsets=subsets,valid=valid,selected=p.selected['unique'],
                   endpoint_classes=classes,distances=distances)


def annotate(inputs, attribution):
    for panel in inputs:
        row=attribution[panel['target']]
        panel['endpoint_classes']={c['draw']:c['e3'] for c in row['candidates'] if c['valid']}
        panel['distances']={(i['i'],i['j']):i['final_fingerprint_distance'] for i in row['pairs']}
        # Recheck that the archived direct E3 matches agree with the triad receipts.
        for p in row['pairs']:
            ij=p['i'],p['j']
            result=p['final_pair_match']
            if result is not None:
                assert panel['pairs'][ij]=={result}
        panel['selected']=row['a3']
        yield panel


def endpoint_witness(panel, labels, wanted, *, modes_differ):
    states=panel['pairs']
    known={i for i,b in panel['valid'].items() if b}
    allowed=[i for i in known if labels[i] in wanted]
    return [ij for ij in combinations(sorted(allowed),2) if states[ij]=={False}
            and (not modes_differ or labels[ij[0]]!=labels[ij[1]])]


def label_report(panel, labels, available, predicted, prior):
    valid=panel['valid']
    known=panel['endpoint_classes']
    by_mode=defaultdict(list)
    graph_by_mode=defaultdict(set)
    for i,v in valid.items():
        if v:
            by_mode[labels[i]].append((i,known[i]))
            graph_by_mode[labels[i]].add(panel['shapes'][i]['z0'])
    rows=[]
    for ij,pair_state in panel['pairs'].items():
        i,j=ij
        if len(pair_state)!=1:
            continue
        distance=panel['distances'][ij]
        assert distance is not None and np.isfinite(distance)
        rows.append(dict(i=i,j=j,same_mode=labels[i]==labels[j],same_e3=True in pair_state,
                          same_z0=panel['shapes'][i]['z0']==panel['shapes'][j]['z0'],distance=float(distance)))
    studied=set(by_mode)
    possible=max(panel['subsets'].values())
    supported=[y for x,y in panel['subsets'].items() if all(labels[i] in predicted for i in x)]
    witnesses=endpoint_witness(panel,labels,predicted,modes_differ=True)
    return dict(target=panel['target'],oracle=possible,observed_delivery=panel['selected'],valid_count=sum(valid.values()),
        observed_distinct_modes=len(studied),mode_counts={str(k):dict(lanes=v,valid_cifs=len(v),
                distinct_full_pool_e3_classes=len({cls for _,cls in v}),distinct_graph_keys=len(graph_by_mode[k])) for k,v in by_mode.items()},
        condition_top3=[str(k) for k in predicted],global_top3=[str(k) for k in prior],
        supported_valid_modes=len(studied&set(predicted)),
        valid_candidates_in_condition_top3=sum(v and labels[i] in predicted for i,v in valid.items()),
        valid_candidates_in_global_top3=sum(v and labels[i] in prior for i,v in valid.items()),
        recognized_labels=sum(x in available for x in labels),
        recognized_valid_labels=sum(v and labels[i] in available for i,v in valid.items()),
        distinct_e3_across_modes_pairs=sum(not r['same_mode'] and not r['same_e3'] for r in rows),
        condition_top3_distinct_mode_e3_pairs=witnesses,
        archived_triads_entirely_in_predicted_modes=len(supported),
        archived_oracle_inside_top3=max(supported,default=None),pair_measurements=rows)


def aggregate(rows):
    pair_rows=[k for r in rows for k in r['pair_measurements']]
    same_e3=[r for r in pair_rows if r['same_e3']]
    different_e3=[r for r in pair_rows if not r['same_e3']]
    cross=np.asarray([[r['valid_candidates_in_condition_top3']-r['valid_candidates_in_global_top3'],r['valid_count']] for r in rows])
    rng=np.random.default_rng(90215)
    simulated=cross[rng.integers(0,len(rows),size=(4000,len(rows)))].sum(axis=1)
    return dict(pools=len(rows),distinct_mode_pools=sum(r['observed_distinct_modes']>=2 for r in rows),
                across_mode_distinct_e3_pools=sum(r['distinct_e3_across_modes_pairs']>0 for r in rows),
                predicted_multi_mode_distinct_e3_witness_pools=sum(bool(r['condition_top3_distinct_mode_e3_pairs']) for r in rows),
                valid=sum(r['valid_count'] for r in rows),candidate_label_transfer=sum(r['recognized_labels'] for r in rows),
                valid_label_transfer=sum(r['recognized_valid_labels'] for r in rows),
                conditional_hit=sum(r['valid_candidates_in_condition_top3'] for r in rows),
                global_hit=sum(r['valid_candidates_in_global_top3'] for r in rows),
                paired_hit_delta_interval=np.quantile(simulated[:,0]/simulated[:,1],[.025,.975]).tolist(),
                false_merge=[sum(r['same_mode'] for r in different_e3),len(different_e3)],
                false_split=[sum(not r['same_mode'] for r in same_e3),len(same_e3)],
                within_mode_distance=quantiles([r['distance'] for r in pair_rows if r['same_mode']]),
                across_mode_distance=quantiles([r['distance'] for r in pair_rows if not r['same_mode']]),
                within_mode_distinct_e3_distance=quantiles([r['distance'] for r in different_e3 if r['same_mode']]),
                across_mode_distinct_e3_distance=quantiles([r['distance'] for r in different_e3 if not r['same_mode']]),
                graph_key_to_e3=dict(different_z0_distinct_e3=sum(not r['same_z0'] for r in different_e3),
                    different_z0_same_e3=sum(not r['same_z0'] for r in same_e3),
                    same_z0_distinct_e3=sum(r['same_z0'] for r in different_e3),same_z0_same_e3=sum(r['same_z0'] for r in same_e3)),
                current_delivery=sum(r['observed_delivery'] for r in rows),original_oracle=sum(r['oracle'] for r in rows),
                pairs=len(pair_rows),unknown_pairs=len(rows)*15-len(pair_rows))


def main():
    _,_,train=historic_data()
    q01=list(annotate(q01_panels(),{r['target']:r for r in read(Q07/'raw/attribution.json')['targets']}))
    excluded={tuple(sorted(p['elements'])) for p in q01}
    bank=[r for r in train if r['anchor_ok'] and r['shape']['elements'] not in excluded]
    assert len(bank)==1834
    bank_elements={r['shape']['elements'] for r in bank}
    modes=Modes([r['shape'] for r in bank])
    train_labels={('Z0_key' if k=='Z0' else k):v for k,v in modes.labels([r['shape'] for r in bank]).items()}
    check=read(Q08/'raw/modes.json')
    archived={('Z0_key' if k=='Z0' else k):{r['target']:r for r in d['targets']}
              for k,d in check['development'].items()}
    cuts={}
    for phase,panels in [('Q01-development',q01),('Q07-pilot',list(q07_records('pilot'))),
                         ('Q07-heldout',list(q07_records('holdout')))]:
        results=defaultdict(list)
        overlap=[]
        for p in panels:
            if tuple(sorted(p['elements'])) in bank_elements:
                overlap.append(p['target'])
                continue
            p_labels=modes.labels(p['shapes'])
            # Computing the condition scores uses only the request and the training bank.
            local=condition_neighbors(p,bank)
            for k in NAMES:
                labels=p_labels['Z0' if k=='Z0_key' else k]
                available=set(train_labels[k])
                prior=top3(Counter(train_labels[k]))
                predicted=top3(Counter(train_labels[k][i] for i in local))
                if phase=='Q01-development':
                    earlier=archived[k][p['target']]
                    assert earlier['labels']==[str(v) for v in labels]
                    assert earlier['top3_local']==[str(v) for v in predicted]
                results[k].append(label_report(p,labels,available,predicted,prior))
        assert len(overlap)+len(results['Z1'])==len(panels)
        cuts[phase]=dict(available_pools=len(panels),excluded_because_element_set_seen=overlap,
                         representations={k:dict(all=aggregate(v),underfilled=aggregate([r for r in v if r['oracle']<3]),
                                                targets=v) for k,v in results.items()})
    main=cuts['Q01-development']['representations']
    assert len(main['Z1']['targets'])==64 and main['Z1']['all']['false_merge']==[303,587]
    assert main['Z1']['underfilled']['distinct_mode_pools']==2
    save(ROOT/'raw/representation.json',dict(fitted_q08_bank=len(bank),panels=cuts,
         original_z0_baseline='NO_MODE_INPUT',z0_key_usage='POST_GENERATION_DIAGNOSTIC_ONLY',
         q08_modes_sha256=sha(Q08/'raw/modes.json'),q07_attribution_sha256=sha(Q07/'raw/attribution.json')))
    print({p:(v['available_pools'],len(v['excluded_because_element_set_seen'])) for p,v in cuts.items()},flush=True)


if __name__=='__main__':
    main()
