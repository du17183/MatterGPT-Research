from collections import Counter, defaultdict
from itertools import combinations
from math import exp, log
from statistics import mean
import sys

from graphs import condition_neighbors, graph_features, historic_data, q01_panels
from q08_common import ARCHIVE, EXPERIMENTS, ROOT, csv_rows, digest, read, save

sys.path.insert(0,str(EXPERIMENTS/'innovation2-eos-equivalence/src'))


def catalog(rows, *, condition_audit=True):
    found=[r for r in rows if r['shape'] is not None]
    counts=Counter(x['shape']['z0'] for x in found)
    strict=Counter(x['shape']['indexed'] for x in found)
    sequences=Counter(x['shape']['sequence'] for x in found)
    shapes=defaultdict(list)
    for row in found:
        shapes[row['shape']['z0']].append(row['shape']['sequence'])
    out=dict(rows=len(rows),parsed=len(found),seq_classes=len(sequences),strict_classes=len(strict),
             normalized_classes=len(counts), normalized_freq_hist=dict(sorted(Counter(counts.values()).items())),
             multi_serial_classes=sum(len(set(v))>1 for v in shapes.values()),
             peak_class_rows=max(counts.values()), repeated_rows=len(found)-len(counts),
             class_certificates=[dict(key=k,rows=v,serializations=len(set(shapes[k]))) for k,v in counts.most_common()])
    if not condition_audit:
        return out
    for field in ('counts','formula','elements'):
        groups=defaultdict(list)
        for row in found:
            groups[row['shape'][field]].append(row)
        comparable=multi=near=0
        for members in groups.values():
            eligible=[(a,b) for a,b in combinations(members,2) if a['phase']==b['phase']
                      and abs(a['energy']-b['energy'])<=.35 and abs(a['gap']-b['gap'])<=.50]
            comparable+=len(eligible)
            hits=sum(a['shape']['z0']!=b['shape']['z0'] for a,b in eligible)
            multi+=hits
            near+=bool(hits)
        out[field]=dict(groups=len(groups), multi_row_groups=sum(len(v)>1 for v in groups.values()),
              graph_count_hist=dict(sorted(Counter(len({r['shape']['z0'] for r in vals}) for vals in groups.values()).items())),
              near_condition_pairs=comparable,near_condition_distinct_graph_pairs=multi,
              groups_with_near_condition_distinct_graphs=near)
    return out


def capture_mass(panel, scores, field='nll_top_p'):
    # The events summed here are disjoint complete sequences, each including its EOS.
    var={}
    for i,shape in enumerate(panel['shapes']):
        if shape is not None and scores[i][field] is not None:
            var.setdefault(shape['sequence'],(shape['z0'],scores[i][field]))
    assert var
    ref=min(nll for _,nll in var.values())
    classes=defaultdict(float)
    for z0,nll in var.values():
        classes[z0]+=exp(ref-nll)
    scale=sum(classes.values())
    return dict(captured_log_probability=log(scale)-ref, max_graph_share_of_captured_probability=max(classes.values())/scale,
                absolute_top_graph_mass_floor=max(classes.values())*exp(-ref),
                effective_captured_graphs=scale**2/sum(x*x for x in classes.values()), scored_distinct=len(var))


def pair_collisions(labels):
    return sum(v*(v-1) for v in Counter(labels).values())/(len(labels)*(len(labels)-1))


def source_identity():
    p81=ARCHIVE/'P81_supervised_data_scaling/manifests'
    p93=ARCHIVE/'P99_legal_endpoint_probability_calibration/reports/P99_offline_artifact_inventory.csv'
    audits=csv_rows(p93)
    legacy=[r for r in audits if r['cohort']=='P93' and r['arm']=='MLE' and r['kind']=='endpoint_archive']
    data=p81/'D20000_rows.json'
    nested=read(p81/'P81_nested_splits.json')['profiles']['20000']
    identifiers=set(nested['groups'])
    assert len(identifiers)==20000
    bound={r['group_id']:r for r in csv_rows(p81/'source_label_aliases.csv')
           if r['group_id'] in identifiers and r['is_bound_label_source']=='True'}
    lock=read(p81/'D20000_training_lock.json')
    return dict(d20000=dict(rows_file_present=data.is_file(), rows_sha256=lock['rows_sha256'],
                            id_count=len(nested['groups']), token_rows_available=None if data.is_file() else 0,
                            recovered_bound_attribute_rows=len(bound),
                            bound_eform_range=[fn(float(x['formation_energy_per_atom']) for x in bound.values()) for fn in (min,max)],
                            bound_gap_range=[fn(float(x['band_gap']) for x in bound.values()) for fn in (min,max)],
                            source_train_csv_present=(ARCHIVE.parent/'repositories/SLICES/data/mp20/train.csv').is_file(),
                            p26_full_sequences_present=(ARCHIVE/'P26_dataset_reconstruction/reports/P26_dataset_B_manifest.csv').is_file()),
                p93_old_legal_probability_archives=[dict(seed=r['seed'],rows=int(r['n_rows']),
                    logits=r['vocabulary_logits'],checkpoint_sha256=r['checkpoint_sha256'],
                    path=r['path'],provided=(ARCHIVE.parent/r['path']).is_file()) for r in legacy])


def main():
    paths,old,original=historic_data()
    anchors=[r for r in original if r['anchor_ok']]
    source=source_identity()
    assert not source['d20000']['rows_file_present'], 'Reaudit authenticated D20000 as soon as available'
    training=[graph_features(r['shape'])[0] for r in anchors]
    gen=list(q01_panels())
    data=read(ROOT/'raw/probability.json')
    scores={(r['target'],r['slot']):r for r in data['rows']}
    shape_rows=[]
    observed=[]
    train_elements={r['shape']['elements'] for r in anchors}
    train_formulas={r['shape']['formula'] for r in anchors}
    for pool in gen:
        shapes=[g for g in pool['shapes'] if g is not None]
        assert len(shapes)==6
        z1=[graph_features(g)[0] for g in shapes]
        nearby=condition_neighbors(pool,anchors)
        distant=Counter(training[i] for i in nearby)
        expected=sum((v/len(nearby))**2 for v in distant.values())
        here=[scores[pool['target'],i] for i in range(6)]
        observable=dict(target=pool['target'],phase=pool['phase'],elements=pool['elements'],energy=pool['energy'],
            oracle=max(pool['subsets'].values()), exact_reduced_formula_train_support=sum(g['formula'] in train_formulas for g in shapes),
            exact_element_set_train_support=tuple(sorted(pool['elements'])) in train_elements,
            sequence_classes=len({g['sequence'] for g in shapes}),indexed_classes=len({g['indexed'] for g in shapes}),
            normalized_classes=len({g['z0'] for g in shapes}),
            **capture_mass(pool,here),pre_top_p=capture_mass(pool,here,'nll_precut'),
            sample_top_graph_share=max(Counter(g['z0'] for g in shapes).values())/6,
            graph_collision=pair_collisions([g['z0'] for g in shapes]),
            proxy_q01_mode_collision=pair_collisions(z1),proxy_training_neighbor_iid_collision=expected,
            mean_early_top_p_entropy=mean(r['early_entropy'] for r in here),mean_early_peak=mean(r['early_max_prob'] for r in here))
        shape_rows.extend(dict(shape=g) for g in shapes)
        observed.append(observable)
    desc=catalog(shape_rows,condition_audit=False)
    numeric=('graph_collision','sample_top_graph_share','max_graph_share_of_captured_probability',
             'captured_log_probability','mean_early_top_p_entropy','mean_early_peak','proxy_q01_mode_collision',
             'proxy_training_neighbor_iid_collision','normalized_classes')
    stats={k:{col:mean(r[col] for r in sub) for col in numeric} for k,sub in (
        ('all',observed),('underfilled',[r for r in observed if r['oracle']<3]),
        ('full',[r for r in observed if r['oracle']==3]))}
    for k,subset in [('all',observed),('underfilled',[r for r in observed if r['oracle']<3]),
                     ('full',[r for r in observed if r['oracle']==3])]:
        stats[k]['post_cut_mass_floor_gt_half']=sum(r['absolute_top_graph_mass_floor']>.50 for r in subset)
        stats[k]['pre_cut_mass_floor_gt_half']=sum(r['pre_top_p']['absolute_top_graph_mass_floor']>.50 for r in subset)
    save(ROOT/'raw/distribution.json',dict(sources=source, source_hashes={k:digest(p) for k,p in paths.items()},
         sets=dict(original_legacy_train=catalog(old),engineering_p17_train=catalog(original),
                   admissible_anchors=catalog(anchors),q01_observed=desc),
         probabilities=dict(tokens=sum(x['tokens'] for x in scores.values()),sample_disagreements=sum(x['mismatch'] for x in scores.values()),
                            zero_support=sum(x['zeros'] for x in scores.values())),
         support=dict(exact_train_element_pools=sum(r['exact_element_set_train_support'] for r in observed),
                      exact_train_formula_proposals=sum(r['exact_reduced_formula_train_support'] for r in observed)),
         observations=observed, statistics=stats))
    print('Training tables parsed',len(old),len(original),len(anchors),'Q01 proposals',len(scores),flush=True)


if __name__=='__main__':
    main()
