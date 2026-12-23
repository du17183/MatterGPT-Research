"""Audit paired source labels and split/support observability without fitting a model."""
from collections import Counter, defaultdict
from itertools import combinations

import numpy as np
from pymatgen.core import Composition
from scipy.stats import spearmanr

from common import ARCHIVE, EXP, P141, P81, Q09, ROOT, E_WINDOW, G_WINDOW, key, read, rows, save


def reduced(formula):
    amounts=Composition(formula).element_composition.fractional_composition.get_el_amt_dict()
    return tuple(sorted((e,round(v,10)) for e,v in amounts.items()))


def source_table():
    audit=read(Q09/'raw/recovery.json')
    pack=read(Q09/'data/D20000_reencoding_candidate_rows.json')
    source=rows(Q09/'data/mp20-public-train.csv')
    assert audit['source_identity_and_label_matches']==len(pack)==20000
    for a,r in zip(audit['rows'],pack,strict=True):
        bound=source[int(a['source_row'].rsplit(':',1)[1])]
        assert (a['group'],a['material'],a['energy'],a['band_gap'])==(r['group'],bound['material_id'],float(bound['formation_energy_per_atom']),float(bound['band_gap']))
        assert abs(r['energy']-a['energy'])<=1e-10
        formula=reduced(r['composition'])
        assert reduced(bound['pretty_formula'])==formula
        yield dict(group=a['group'],material=a['material'],source_row=a['source_row'],cif=a['cif_sha256'],
                   seq=key(tuple(r['ids'])),z0=a['reencoded']['z0'],composition=formula,phase=r['system'],
                   elements=tuple(e for e,_ in formula),energy=a['energy'],gap=a['band_gap'],
                   token_authentication='D1847_ROW_SHA' if a['group'].startswith('cif_') else 'REENCODED_ONLY')


def quantiles(vals):
    if not len(vals):
        return dict(n=0)
    values=np.asarray(vals,dtype=float)
    return dict(n=len(values),mean=float(values.mean()),sd=float(values.std(ddof=int(len(values)>1))),
                **dict(zip(('min','q01','q05','q25','median','q75','q95','q99','max'),
                           np.quantile(values,[0,.01,.05,.25,.5,.75,.95,.99,1]).tolist())))


def count_pairs(y):
    pairs=Counter()
    out=[]
    for formula,subset in y.items():
        e=[r['energy'] for r in subset]
        g=[r['gap'] for r in subset]
        e_span=max(e)-min(e)
        g_span=max(g)-min(g)
        if len(subset)>1:
            for a,b in combinations(subset,2):
                if a['z0']==b['z0'] or a['cif']==b['cif']:
                    pairs['excluded_known_equal']+=1
                    continue
                de=abs(a['energy']-b['energy']); dg=abs(a['gap']-b['gap'])
                pairs['different_observed_graph_or_cif']+=1
                for cutoff in (.02,.05,.10,.35):
                    pairs[f'eform_delta_ge_{cutoff}']+=de>=cutoff
                for cutoff in (.10,.25,.50,1.0):
                    pairs[f'gap_delta_ge_{cutoff}']+=dg>=cutoff
                pairs['energy_ge_0p70_and_gap_le_0p50']+=de>=.70 and dg<=.50
                pairs['gap_ge_1p0_and_energy_le_0p35']+=dg>=1.0 and de<=.35
        out.append(dict(formula=formula,structures=len(subset),energy_span=e_span,gap_span=g_span,
                        distinct_graphs=len({r['z0'] for r in subset}),groups=[r['group'] for r in subset]))
    return out,pairs


def alias_audit(corpus):
    actual={r['group'] for r in corpus}
    by_group=defaultdict(list)
    for r in rows(P81/'source_label_aliases.csv'):
        if r['group_id'] in actual:
            by_group[r['group_id']].append(r)
    assert len(by_group)==len(actual)
    discrepancies=[]
    duplicates=0
    for group,items in by_group.items():
        assert sum(r['is_bound_label_source']=='True' for r in items)==1
        if len(items)<2:
            continue
        duplicates+=1
        e=[float(r['formation_energy_per_atom']) for r in items]
        g=[float(r['band_gap']) for r in items]
        es=max(e)-min(e); gs=max(g)-min(g)
        exact=[]
        for i,j in combinations(range(len(items)),2):
            if items[i]['cif_sha256']==items[j]['cif_sha256'] and (abs(e[i]-e[j])>1e-8 or abs(g[i]-g[j])>1e-8):
                exact.append([items[i]['source_identity'],items[j]['source_identity']])
        if es>1e-8 or gs>1e-8:
            discrepancies.append(dict(group=group,energy_span=es,gap_span=gs,n_rows=len(items),
                                      outside_historic_tolerance=es>.050000000001 or gs>.100000000001,
                                      byte_identical_cif_conflicts=exact,aliases=[r['source_identity'] for r in items]))
    return dict(multi_source_groups=duplicates, differing_label_groups=len(discrepancies),
                exceeding_historical_conflict_window=sum(x['outside_historic_tolerance'] for x in discrepancies),
                byte_identical_cif_conflict_groups=sum(bool(x['byte_identical_cif_conflicts']) for x in discrepancies),
                discrepancies=discrepancies,known_calc_protocol='CDVAE-distributed Materials Project snapshot; per-material correction/task UNKNOWN')


def equivalence(corpus):
    leaders=list(range(len(corpus)))
    def root(i):
        while leaders[i]!=i:
            leaders[i]=leaders[leaders[i]]
            i=leaders[i]
        return i
    owners={}
    by_source={r['source_row']:i for i,r in enumerate(corpus)}
    for i,r in enumerate(corpus):
        for method in ('cif','seq','z0'):
            new=(method,r[method]); old=owners.setdefault(new,i)
            x,y=sorted((root(i),root(old)))
            leaders[y]=x
    certified_links=0
    for p in sorted((ARCHIVE/'P26_dataset_reconstruction/data').glob('matches_*csv')):
        for row in rows(p):
            if row.get('agreement')=='MATCH' and row.get('first') in by_source and row.get('second') in by_source:
                i,j=by_source[row['first']],by_source[row['second']]
                x,y=sorted((root(i),root(j)))
                leaders[y]=x
                certified_links+=1
    return [root(i) for i in range(len(corpus))],certified_links


def split_audit(corpus,eq):
    clean=[]
    for kind in ('random_row','unseen_composition','known_equivalence_isolated'):
        which=[]
        for i,row in enumerate(corpus):
            group={'random_row':row['group'],'unseen_composition':row['composition'],
                   'known_equivalence_isolated':corpus[eq[i]]['group']}[kind]
            which.append(int(key(('Q10-10071',group))[:12],16)%5==0)
        bank=[row for i,row in enumerate(corpus) if not which[i]]
        check=[row for i,row in enumerate(corpus) if which[i]]
        compare=[eq[i] for i in range(len(eq)) if which[i]]
        eq_bank={eq[i] for i in range(len(eq)) if not which[i]}
        targets={k:{r[k] for r in bank} for k in ('composition','elements','z0','seq','cif')}
        grouped=defaultdict(list)
        for r in bank:
            grouped[r['composition']].append(r)
        support=Counter()
        for goal in check:
            near=grouped[goal['composition']]
            good_e=[r for r in near if abs(r['energy']-goal['energy'])<=E_WINDOW]
            good_g=[r for r in near if abs(r['gap']-goal['gap'])<=G_WINDOW]
            joint=[r for r in good_e if abs(r['gap']-goal['gap'])<=G_WINDOW]
            support.update(dict(same_formula_eform=bool(good_e),same_formula_gap=bool(good_g),
                                same_formula_joint=bool(joint),same_formula_joint_3_graphs=len({r['z0'] for r in joint})>=3))
        clean.append(dict(strategy=kind,train=len(bank),validation=len(check),
                         rows_seen={k:sum(r[k] in values for r in check) for k,values in targets.items()},
                         row_equivalence_overlap=sum(c in eq_bank for c in compare),observed_support=support,
                         withheld_source_groups=[r['group'] for r in check]))
    return clean


def classify(x, bounds, n_local):
    if x<bounds['min'] or x>bounds['max']:
        return 'outside_observed_range'
    if x<bounds['q05'] or x>bounds['q95']:
        return 'boundary_tail'
    if n_local<100:
        return 'sparse_interior'
    return 'dense_interior'


def targets(corpus,e_bounds,g_bounds):
    groups=defaultdict(list)
    for r in corpus:
        groups[r['elements']].append(r)
    wanted=[]
    for path in sorted((EXP/'innovation2-q01-oracle/config').glob('roster-*.json')):
        for r in read(path):
            atoms=r['raw'].split()
            prefix=atoms[:next(i for i,w in enumerate(atoms) if w.isdecimal())]
            first=next(i for i,w in enumerate(prefix) if w in r['composition'].split())
            comp=reduced(dict(Counter(prefix[first:])))
            wanted.append(dict(panel='Q01',target=r['structure_group'],condition_e=r['property'],condition_g=r['gap'],
                               phase=r['phase'],composition=comp,condition_is_gap_input=False))
    p141_targets={}
    for r in rows(P141/'P141_data_and_condition_response/paired_dual_condition_logits.csv'):
        value=tuple(float(r[k]) for k in ('eform_low','eform_high','gap_low','gap_high'))
        assert p141_targets.setdefault(r['target'],value)==value
    assert len(p141_targets)==12
    for target,(el,eh,gl,gh) in p141_targets.items():
        for arm,re,rg in [('LL',el,gl),('LH',el,gh),('HL',eh,gl),('HH',eh,gh)]:
            wanted.append(dict(panel='P141',target=target,arm=arm,condition_e=re,condition_g=rg,
                               phase=None,composition=(),condition_is_gap_input=True,
                               exact_composition_support='UNKNOWN_PILOT_FORMULA_MISSING'))
    energies=np.asarray([v['energy'] for v in corpus]); gaps=np.asarray([v['gap'] for v in corpus])
    for e in (-2.,-1.5,-1.,-.5,-5.,-5.5,.2):
        wanted.append(dict(panel='global-diagnostic',target=f'E={e}',condition_e=e,condition_g=None,phase=None,composition=(),condition_is_gap_input=False))
    for g in (0.,.5,1.,2.,3.,4.,6.,8.,10.,18.5):
        wanted.append(dict(panel='global-diagnostic',target=f'Gap={g}',condition_e=None,condition_g=g,phase=None,composition=(),condition_is_gap_input=True))
    for e in (-2.,-1.5,-1.,-.5):
        for g in (0.,1.,2.,3.,4.,6.):
            wanted.append(dict(panel='global-joint-grid',target=f'{e},{g}',condition_e=e,condition_g=g,phase=None,composition=(),condition_is_gap_input=True))
    for w in wanted:
        e,g=w['condition_e'],w['condition_g']
        mele=np.ones(len(corpus),dtype=bool) if e is None else abs(energies-e)<=E_WINDOW
        mgap=np.ones(len(corpus),dtype=bool) if g is None else abs(gaps-g)<=G_WINDOW
        w.update(global_e_neighbors=int(mele.sum()) if e is not None else None,global_gap_neighbors=int(mgap.sum()) if g is not None else None,
                 global_joint_neighbors=int((mele&mgap).sum()) if e is not None and g is not None else None,
                 e_region=classify(e,e_bounds,int(mele.sum())) if e is not None else None,
                 gap_region=classify(g,g_bounds,int(mgap.sum())) if g is not None else None)
        composition=w['composition']
        if not composition:
            continue
        elemental=groups[tuple(k for k,_ in composition)]
        exact=[r for r in elemental if r['composition']==composition]
        e_near=[r for r in exact if abs(r['energy']-e)<=E_WINDOW]
        g_near=[r for r in exact if abs(r['gap']-g)<=G_WINDOW]
        both=[r for r in e_near if abs(r['gap']-g)<=G_WINDOW]
        syms=[r for r in both if r['phase']==w['phase']]
        w.update(exact_formula=len(exact),same_set=len(elemental),e_neighbors=len(e_near),gap_neighbors=len(g_near),joint_neighbors=len(both),
                 joint_same_phase=len(syms),joint_distinct_graphs=len({r['z0'] for r in both}),
                 reachability=('A_CLOSE_TRAINING_LABELS' if both else 'B_EXISTING_FORMULA_WITHOUT_NEAR_JOINT_LABELS' if exact else
                               'C_GLOBAL_SUPPORT_SPARSE_AND_FORMULA_ABSENT' if w['global_joint_neighbors']<100 else 'D_PHYSICAL_REACHABILITY_UNKNOWN_NO_EXACT_FORMULA'))
    return wanted


def main():
    corpus=list(source_table())
    exact=defaultdict(list)
    for row in corpus:
        exact[row['composition']].append(row)
    graphs,contrasts=count_pairs(exact)
    eq,links=equivalence(corpus)
    e=[r['energy'] for r in corpus]; g=[r['gap'] for r in corpus]
    et,gt=quantiles(e),quantiles(g)
    assert len(corpus)==20000 and len({r['group'] for r in corpus})==20000
    save(ROOT/'raw/property_data.json',dict(label_sources='Q09 verified physical CIF/source MP20 snapshot rows',
         n=len(corpus), authentic_original_token_rows=sum(r['token_authentication']=='D1847_ROW_SHA' for r in corpus),
         energy=et,gap=gt, zero_gap=sum(i==0. for i in g),positive_gap_gt_4=sum(i>4 for i in g),
         pearson=float(np.corrcoef(e,g)[0,1]),spearman=float(spearmanr(e,g).statistic),
         comp_histograms=dict(formulas=len(exact),formula_size_hist=Counter(len(v) for v in exact.values()),
                              energy_span_ge_point70=sum(x['energy_span']>=.7 for x in graphs),
                              gap_span_ge_1=sum(x['gap_span']>=1 for x in graphs),both_span=sum(x['energy_span']>=.7 and x['gap_span']>=1 for x in graphs)),
         known_source_match_links=links,known_structure_components=len(set(eq)),known_equals_pairs_and_label_contrasts=contrasts,
         alias_audit=alias_audit(corpus),splits=split_audit(corpus,eq),target_support=targets(corpus,et,gt),composition_records=graphs,
         data_rows=corpus))
    print('labels',len(corpus),'verified grouping',len(exact),'equivalence components',len(set(eq)),flush=True)


if __name__=='__main__':
    main()
