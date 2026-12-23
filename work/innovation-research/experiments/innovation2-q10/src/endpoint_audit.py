"""Recompute condition results from frozen endpoints, keeping all denominators explicit."""
from collections import Counter, defaultdict
from hashlib import sha256
from statistics import mean
import sys

import numpy as np
from scipy.stats import spearmanr

from common import ARCHIVE, EXP, P141, P97, Q08, ROOT, E_WINDOW, G_WINDOW, read, rows, save

sys.path.insert(0,str(Q08/'src'))
from graphs import graph

Q01=EXP/'innovation2-q01-oracle'


def scalar(values):
    return mean(values) if values else None


def rho(xs,ys):
    return float(spearmanr(xs,ys).statistic) if len(xs)>=2 and len(set(xs))>=2 and len(set(ys))>=2 else None


def interval(values):
    if not values:
        return None
    n=len(values)
    a=np.asarray(values)
    rng=np.random.default_rng(101781)
    bootstrap=a[rng.integers(0,n,(8000,n))].mean(axis=1)
    return np.quantile(bootstrap,[.025,.975]).tolist()


def measure(pool, slots):
    valid=[r for r in pool if r.get('valid')]
    e=[abs(r['eform']-r['target']) for r in valid if r['eform'] is not None]
    g=[abs(r['gap']-r['reference_gap']) for r in valid if r['gap'] is not None]
    e_hit=sum(x<=E_WINDOW for x in e)
    g_hit=sum(x<=G_WINDOW for x in g)
    both=[r for r in valid if r['eform'] is not None and r['gap'] is not None]
    joint=[r for r in both if abs(r['eform']-r['target'])<=E_WINDOW and abs(r['gap']-r['reference_gap'])<=G_WINDOW]
    return dict(slots=slots,reasonable=len(valid),unique=len({r['e3'] for r in valid}),
        eform_measured=len(e),gap_measured=len(g),joint_measured=len(both),eform_hit=e_hit,gap_hit=g_hit,joint=len(joint),
        joint_unique=len({r['e3'] for r in joint}),
        eform_error_sum=sum(e),gap_error_sum=sum(g),eform_mean=scalar([r['eform'] for r in valid if r['eform'] is not None]),
        gap_mean=scalar([r['gap'] for r in valid if r['gap'] is not None]))


def endpoint_panel():
    meta=read(ROOT/'raw/property_data.json')
    support={r['target']:r for r in meta['target_support'] if r['panel']=='Q01'}
    known_train_cif={r['cif'] for r in meta['data_rows']}
    known_train_graph={r['z0'] for r in meta['data_rows']}
    index=Counter()
    all_rows=[]
    for x in read(Q01/'raw/oracle-audit.json')['targets']:
        block=x['block']
        folder=Q01/'raw'/f'block-{block}'/f'pool_{index[block]:03d}'
        index[block]+=1
        req=support[x['target']]
        filename=folder/'pools.json'
        queue=read(folder/'queue.json')
        assert all(q['condition']['formation_energy_per_atom']==req['condition_e'] for q in queue)
        archived=[]
        if filename.is_file():
            pool,=read(filename)
            assert all(r['target_id']==x['target'] and r['reference_gap']==req['condition_g'] for r in pool['rows'])
            assert [q['request_id'] for q in queue]==[r['id'] for r in pool['rows']]
            archived=pool['rows']
        else:
            assert all(s['unique']==0 and s['reasonable']==0 for s in x['selected'].values())
        baseline=measure(archived,6)
        path=Q01/x['selected']['A3']['path']/'pools.json'
        triplet=read(path)[0]['rows'] if path.is_file() else []
        actual=measure(triplet,3)
        assert actual['unique']==x['selected']['A3']['unique'] and actual['reasonable']==x['selected']['A3']['reasonable']
        assert baseline['reasonable']==x['selected']['A6']['reasonable'] or baseline['reasonable']>=x['selected']['A6']['reasonable']
        checked=[]
        for i,r in enumerate(archived):
            if not r['valid']:
                continue
            cif=folder/f'draw-{i:03d}/p96/structures/0000.cif'
            exists=cif.is_file()
            match=sha256(cif.read_bytes()).hexdigest()==r['cif_sha'] if exists else None
            topology=graph(queue[i]['slices'])
            checked.append(dict(file=str(cif.relative_to(EXP)),present=exists,sha_matches=match,
                                cif_sha=r['cif_sha'],eform=r['eform'],P0=r['P0'],gap=r['gap'],e3=r['e3'],
                                known_train_same_cif_bytes=r['cif_sha'] in known_train_cif,
                                known_train_same_fixed_site_graph=topology['z0'] in known_train_graph if topology else None))
        all_rows.append(dict(target=x['target'],block=block,request=req,all_six=baseline,online_three=actual,archived_cifs=checked))
    return all_rows


def totals(data):
    out=Counter()
    for r in data:
        out.update({k:v for k,v in r.items() if v is not None and not k.endswith('_mean')})
    return dict(out,eform_mae=out['eform_error_sum']/out['eform_measured'] if out['eform_measured'] else None,
                gap_mae=out['gap_error_sum']/out['gap_measured'] if out['gap_measured'] else None)


def archive_reports():
    p17=ARCHIVE/'P17_cross_attention/reports'
    result17={}
    for name in ('eform','bandgap','joint'):
        group=[r for r in rows(p17/'P17_experiment_summary.csv') if r['task']==name and r['model']=='M0' and r['decoder']=='C2' and r['train_seed'].isdigit()]
        assert len(group)==3
        result17[name]={k:sum(int(i[k]) for i in group) for k in ('n','reasonable','hit','unique')}
        for attr in ('formation_energy_per_atom','band_gap'):
            n=sum(int(r[f'{attr}_mae_n']) for r in group)
            result17[name][attr]=dict(n=n,mae=sum(float(r[f'{attr}_mae'])*int(r[f'{attr}_mae_n']) for r in group
                                                  if int(r[f'{attr}_mae_n']))/n if n else None)
    p97s=rows(P97/'reports/P97_condition_swap.csv')
    swap=[r for r in p97s if r['arm']=='MLE' and r['split']=='test' and r['role']=='TOTAL']
    assert len(swap)==3, {r['role'] for r in p97s}
    curves=[v for v in rows(P97/'reports/P97_condition_response.csv') if v['arm']=='MLE']
    proxies=[v for v in rows(P97/'reports/P97_proxy_results.csv') if v['arm']=='MLE']
    assert len(curves)==6 and len(proxies)==36
    p= P141/'P141_data_and_condition_response'
    tvs=defaultdict(list)
    for t in rows(p/'paired_dual_condition_logits.csv'):
        tvs[t['intervention'],t['role']].append(float(t['mean_TV']))
    tv_roles={f'{i}/{j}':dict(n=len(v),mean=mean(v)) for (i,j),v in tvs.items()}
    factorial={}
    fx=rows(p/'factorial_free_response.csv')
    for level in ('RAW','D2','D4'):
        chunk=[v for v in fx if v['selection']==level]
        assert len(chunk)==12
        factorial[level]={}
        for k in [k for k in chunk[0] if k not in ('target','selection')]:
            values=[float(x[k]) for x in chunk if x[k]]
            factorial[level][k]=dict(effect=scalar(values),n=len(values),bootstrap95=interval(values),
                                     positive=sum(v>0 for v in values))
    a=read(P141/'data/baseline_response/assembly_receipt.json')
    assert a['rows']==576 and a['paired']
    ids={r['arm']:dict(seed=r['receipt']['weight'],requests=r['receipt']['requests'],
           filename=r['source'],sha256=r['sha256'],local_raw_exists=(ARCHIVE.parent/r['source'].removeprefix('@PROJECT_ROOT@/')).is_file())
         for r in a['sources']}
    return dict(single_and_joint_fixed_old_p17=result17, eform_p97=dict(teacher_forced_swaps=swap, curves=curves, proxy_rows=proxies),
        dual_p141=dict(paired_terminal_receipt=ids, checkpoint_manifests=read(P141/'manifests/baseline_checkpoints.json'),
          teacher_forced_tv=tv_roles,pooled_property_receipts=rows(P141/'data/baseline_response/all_arm_summary.csv'),factorial=factorial))


def counterfactual_metrics():
    audit=read(ROOT/'raw/counterfactual.json')
    arms=defaultdict(list)
    panels=audit['panels']
    for p in panels:
        original={r['tape']:r for r in p['rows'] if r['arm']=='original'}
        assert all(v['archived_token_match'] for v in original.values())
        for a in p['rows']:
            b=original[a['tape']]
            arms[a['arm']].append(dict(target=p['target'],tape=a['tape'],
                perturbation=a['property_input']!=b['property_input'] or a['arm']=='removed',
                sequence_changed=a['slices']!=b['slices'],graph_changed=a['branch_graph_key']!=b['branch_graph_key'],
                proof_ready=a['rank']==3 and a['components']==1,nll_gain=a['fixed_prefix_metrics']['intervention_nll']-a['fixed_prefix_metrics']['baseline_nll'],
                tv_pre=a['fixed_prefix_metrics']['tv_before_top_kp'],tv_post=a['fixed_prefix_metrics']['tv_after_top_kp']))
    result={}
    for k,v in arms.items():
        summaries={}
        for name,sample in [('all',v),('with_actual_intervention',[s for s in v if s['perturbation']])]:
            grouped=defaultdict(list)
            for r in sample:
                grouped[r['target']].append(r)
            summaries[name]=dict(n=len(sample),changed_tokens=sum(r['sequence_changed'] for r in sample),
                changed_graphs=sum(r['graph_changed'] for r in sample),connected_rank3=sum(r['proof_ready'] for r in sample),
                delta_nll=scalar([r['nll_gain'] for r in sample]),tv_pre=scalar([r['tv_pre'] for r in sample]),tv_post=scalar([r['tv_post'] for r in sample]),
                paired_group_delta_nll_95=interval([mean(r['nll_gain'] for r in group) for group in grouped.values()]))
        result[k]=summaries
    return dict(arms=result,match_original_30=True, params=audit['checkpoints'],
        different_tape_same_condition_graph_changes=sum(p['rows'][0]['branch_graph_key']!=p['rows'][1]['branch_graph_key'] for p in panels),
        different_tape_same_condition_token_changes=sum(p['rows'][0]['slices']!=p['rows'][1]['slices'] for p in panels))


def main():
    raw=endpoint_panel()
    groups={}
    for field in ('e_region','gap_region','reachability'):
        by=defaultdict(list)
        for r in raw:
            by[r['request'][field]].append(r)
        groups[field]={name:dict(compositions=len(rs),all_six=totals([r['all_six'] for r in rs]),
                                  online=totals([r['online_three'] for r in rs])) for name,rs in by.items()}
    formula={}
    for status in (False,True):
        subset=[r['online_three'] for r in raw if bool(r['request']['exact_formula'])==status]
        formula['seen' if status else 'not_in_D20000']=dict(compositions=len(subset),online=totals(subset))
    co=[r for r in raw if r['all_six']['eform_mean'] is not None and r['all_six']['gap_mean'] is not None]
    cifs=[c for r in raw for c in r['archived_cifs']]
    save(ROOT/'raw/condition_audit.json',dict(q01=dict(raw=raw, all_six=totals([r['all_six'] for r in raw]),
        online=totals([r['online_three'] for r in raw]), groups=groups,formula= formula,
        cifs_available=sum(c['present'] for c in cifs),cifs_hash_matching=sum(c['sha_matches'] is True for c in cifs),
        known_train_cif_byte_overlaps=sum(c['known_train_same_cif_bytes'] for c in cifs),
        known_train_fixed_site_graph_overlaps=sum(c['known_train_same_fixed_site_graph'] is True for c in cifs),
        graph_equality_missing=sum(c['known_train_same_fixed_site_graph'] is None for c in cifs),
        within_formula_intervention_endpoints='UNKNOWN_NO_NEW_RECONSTRUCTION',across_composition_means=dict(n=len(co),
           eform_target_proxy_spearman=rho([r['request']['condition_e'] for r in co],[r['all_six']['eform_mean'] for r in co]),
           gap_reference_proxy_spearman=rho([r['request']['condition_g'] for r in co],[r['all_six']['gap_mean'] for r in co]))),
        archived=archive_reports(), counterfactual=counterfactual_metrics()))
    print('Q01 endpoint pools',len(raw),'and paired condition traces verified',flush=True)


if __name__=='__main__':
    main()
