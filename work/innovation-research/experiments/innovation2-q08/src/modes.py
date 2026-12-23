from collections import Counter, defaultdict
from itertools import combinations
from math import log
from statistics import mean
import sys

import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from graphs import canonical, condition_neighbors, graph_features, historic_data, q01_panels
from q08_common import EXPERIMENTS, ROOT, key, save

sys.path.insert(0,str(EXPERIMENTS/'innovation2-eos-equivalence/src'))

SEED=8403


def transformed(g, rng, relabel):
    n=g['n']
    order=rng.permutation(n) if relabel else np.arange(n)
    axes=rng.permutation(3)
    signs=rng.choice((-1,1),3)
    shift=rng.integers(-2,3,size=(n,3))
    edges=[]
    for a,b,w in g['edges']:
        w2=tuple(int(w[k]*s+shift[b,i]-shift[a,i]) for i,(k,s) in enumerate(zip(axes,signs)))
        x,y=int(order[a]),int(order[b])
        edges.append(min((x,y,w2),(y,x,tuple(-j for j in w2))))
    rng.shuffle(edges)
    atom=tuple(g['symbols'][int(i)] for i in np.argsort(order))
    return dict(g,symbols=atom,edges=edges,z0=key(canonical((g['header']+atom,tuple(edges)))))


class Modes:
    def __init__(self, train):
        vals=[graph_features(q) for q in train]
        self.scale=StandardScaler().fit(np.stack([x[1] for x in vals]))
        self.topology=KMeans(n_clusters=8,random_state=SEED,n_init=15).fit(self.scale.transform(np.stack([x[1] for x in vals])))
        self.wl=KMeans(n_clusters=8,random_state=SEED,n_init=15).fit(np.stack([x[2] for x in vals]))

    def labels(self, shapes):
        feat=[graph_features(g) for g in shapes]
        continuous=np.stack([x[1] for x in feat])
        wl=np.stack([x[2] for x in feat])
        return dict(Z0=[g['z0'] for g in shapes], Z1=[x[0] for x in feat],
                    Z2=self.topology.predict(self.scale.transform(continuous)).tolist(),
                    Z3_proxy=self.wl.predict(wl).tolist())


def metrics(rows):
    number=sum(rows.values())
    counts=np.asarray(list(rows.values()))
    p=counts/number
    return dict(count=number, classes=len(counts), largest_frac=float(p.max()),
                normalized_entropy=float(-sum(float(v)*log(float(v)) for v in p)/log(len(p))) if len(p)>1 else 0.,
                singleton_classes=int(sum(counts==1)), frequency={str(k):v for k,v in rows.most_common()})


def top3(counts):
    return [x for x,_ in sorted(counts.items(),key=lambda v:(-v[1],str(v[0])))[:3]]


def panel_metrics(panel, labels, fit_counts, prior, nearby):
    local=top3(Counter(nearby))
    eval_pairs=Counter()
    for (a,b),states in panel['pairs'].items():
        if len(states)==1:
            eval_pairs[('same_' if labels[a]==labels[b] else 'different_')+('duplicate' if True in states else 'distinct')]+=1
        elif states:
            eval_pairs['ambiguous']+=1
    usable=[i for i,r in panel['valid'].items() if r]
    subsets=panel['subsets']
    assert len(subsets)==20
    possible=max(subsets.values())
    diverse=[y for x,y in subsets.items() if len({labels[i] for i in x})==3]
    hit_local=sum(labels[i] in local for i in usable)
    hit_prior=sum(labels[i] in prior for i in usable)
    local_uses=[]
    prior_uses=[]
    for x,y in subsets.items():
        if all(labels[i] in local for i in x):
            local_uses.append(y)
        if all(labels[i] in prior for i in x):
            prior_uses.append(y)
    return dict(target=panel['target'],labels=[str(v) for v in labels],valid=len(usable),
                generation_coverage=sum(v in fit_counts for v in labels),
                useful_coverage=sum(labels[i] in fit_counts for i in usable),
                distinct_labels=len(set(labels)),distinct_valid_labels=len({labels[i] for i in usable}),
                pairs=eval_pairs,possible=possible, distinct_modes_reachable=bool(diverse),
                unique_with_three_distinct_modes=max(diverse,default=0),
                distinct_mode_with_fallback=max(diverse,default=possible),
                two_arm_local_count=hit_local,two_arm_prior_count=hit_prior,
                top3_local=[str(v) for v in local],top3_prior=[str(v) for v in prior],
                local_top3_oracle=max(local_uses,default=0),prior_top3_oracle=max(prior_uses,default=0))


def summarized(rows):
    valid=sum(r['valid'] for r in rows)
    local=sum(r['two_arm_local_count'] for r in rows)
    prior=sum(r['two_arm_prior_count'] for r in rows)
    records=np.asarray([[r['two_arm_local_count']-r['two_arm_prior_count'],r['valid']] for r in rows])
    rg=np.random.default_rng(SEED)
    totals=records[rg.integers(0,len(rows),(4000,len(rows)))].sum(axis=1)
    diff=totals[:,0]/totals[:,1]
    pairs=Counter()
    for r in rows:
        pairs.update(r['pairs'])
    duplicate_n=pairs['same_duplicate']+pairs['different_duplicate']
    distinct_n=pairs['same_distinct']+pairs['different_distinct']
    under=[r for r in rows if r['possible']<3]
    return dict(n_pools=len(rows),coverage_count=sum(r['generation_coverage'] for r in rows),
                useful_coverage=sum(r['useful_coverage'] for r in rows), useful_count=valid,
                mean_classes=mean(r['distinct_labels'] for r in rows),
                n_pools_valid_at_least_two_modes=sum(r['distinct_valid_labels']>=2 for r in rows),
                n_pools_valid_at_least_three_modes=sum(r['distinct_valid_labels']>=3 for r in rows),
                underfilled_valid_at_least_two_modes=sum(r['distinct_valid_labels']>=2 for r in under),
                label_pairs=pairs,duplicate_sensitivity=pairs['same_duplicate']/duplicate_n,
                E3_distinct_false_merge=pairs['same_distinct']/distinct_n,
                pool_oracle=sum(r['possible'] for r in rows),
                reachable_three_distinct_modes=sum(r['distinct_modes_reachable'] for r in rows),
                distinct_constraint_raw_oracle=sum(r['unique_with_three_distinct_modes'] for r in rows),
                distinct_mode_with_fallback=sum(r['distinct_mode_with_fallback'] for r in rows),
                local_top3_oracle=sum(r['local_top3_oracle'] for r in rows),prior_top3_oracle=sum(r['prior_top3_oracle'] for r in rows),
                local_top3_valid=local, prior_top3_valid=prior, local_delta_ci_95=np.quantile(diff,[.025,.975]).tolist())


def main():
    _,_,original=historic_data()
    targets=list(q01_panels())
    anchors=[q for q in original if q['anchor_ok']]
    forbidden={tuple(sorted(p['elements'])) for p in targets}
    training=[q for q in anchors if q['shape']['elements'] not in forbidden]
    shapes=[q['shape'] for q in training]
    assert {g['elements'] for g in shapes}.isdisjoint(forbidden)
    modes=Modes(shapes)
    baseline=modes.labels(shapes)
    priors={k:top3(Counter(v)) for k,v in baseline.items()}
    train_hist={k:metrics(Counter(v)) for k,v in baseline.items()}
    observed=defaultdict(list)
    for p in targets:
        local_shapes=p['shapes']
        assert all(v is not None for v in local_shapes)
        near=condition_neighbors(p,training)
        for lab,values in modes.labels(local_shapes).items():
            observed[lab].append(panel_metrics(p,values,set(baseline[lab]),priors[lab],
                                               [baseline[lab][i] for i in near]))
    gen_counts={k:metrics(Counter(v for row in p for v in row['labels'])) for k,p in observed.items()}
    rng=np.random.default_rng(SEED)
    chosen=rng.choice(len(shapes),64,replace=False)
    original_labels=modes.labels([shapes[i] for i in chosen])
    invariance={}
    for relabel in (False,True):
        modified=modes.labels([transformed(shapes[i],rng,relabel) for i in chosen])
        invariance['chart_and_relabel' if relabel else 'chart_fixed_sites']={k:sum(a==b for a,b in zip(v,original_labels[k],strict=True)) for k,v in modified.items()}
    development={k:dict(summary=summarized(v),q01_labels=gen_counts[k],targets=v) for k,v in observed.items()}
    save(ROOT/'raw/modes.json',dict(train_anchors=len(shapes),removed_same_element_sets=len(anchors)-len(training),
         development_targets=len(targets),mode_count_clusters=8,
         external_element_sets_seen=0, frozen_trainable_encoder='UNAVAILABLE',invariance_cases=64,
         invariance=invariance,training_metrics=train_hist,development=development))
    print('Mode labels fit from training anchors',len(shapes),'Q01 pools',len(targets),flush=True)


if __name__=='__main__':
    main()
