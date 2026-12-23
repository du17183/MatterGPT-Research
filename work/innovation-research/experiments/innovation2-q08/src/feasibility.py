from decimal import Decimal
from math import floor

from q08_common import EXPERIMENTS, ROOT, digest, read, save

HISTORY = EXPERIMENTS / 'innovation2-routing-confirm'


def span(intervals, start, end):
    cursor = start
    duration = 0.0
    for a, b in sorted(intervals):
        left, right = max(a, cursor), min(b, end)
        if right > left:
            duration += right - left
            cursor = right
    return duration


def interval(row):
    return row['start'], row['end']


def history(phase, group, arm, receipt):
    prefix = f'{phase}-{group}-{arm}'
    root = HISTORY / 'raw' / prefix
    measurements = read(root.with_name(prefix+'-generate') / 'results.json')['measurements']
    runtime = read(root / 'runtime.json')
    start = runtime['start']
    delivered = [read(p)['pools'][0]['delivered'] for p in root.glob('pool_*/pipeline_result.json')]
    assert len(delivered)==receipt['completed_D4_pools']
    finish = max(delivered)
    elapsed = finish-start
    assert abs(elapsed-receipt['total_s']) < .025
    files = sorted(root.glob('pool_*/draw-*.runtime.json'))
    assert len(files) == len(measurements)*3
    reports = [read(path) for path in files]
    evaluations = [read(path) for path in sorted(root.glob('pool_*/evaluation_runtime.json'))]
    generation = [interval(p) for p in measurements]
    b3 = [interval(p) for p in reports if p['outcome'] not in ('GENERATION_FILTER',)]
    d4 = [interval(p['d4']) for p in evaluations if p.get('d4')]
    props = [(p[k]['first_proxy_started'],p[k]['last_proxy_finished'])
             for p in evaluations for k in ('p0','alignn')
             if p.get(k) and p[k].get('first_proxy_started') is not None and p[k].get('last_proxy_finished') is not None]
    occupancy = {name: span(values,start,finish) for name,values in
                 [('generation',generation),('b3',b3),('d4',d4),('properties',props)]}
    return dict(unique=receipt['reasonable_unique'], generated=receipt['proposal']['rows'],
                slots=len(files), total_s=elapsed, receipt_total_s=receipt['total_s'],
                cifs_min=receipt['reasonable_unique']*60/elapsed,
                phase_s=occupancy, phase_pct={k: v/elapsed*100 for k,v in occupancy.items()},
                phase_union_s=span(generation+b3+d4+props,start,finish),
                last_b3_s=receipt['clock']['p96_finish_s'], gpu_capture_s=sum(p['capture_s'] for p in measurements),
                generation_process_s=receipt['clock']['generate_exit_s'],
                model_ready_s=next(p['ready'] for p in receipt['clock']['readiness'] if p['name']=='model_ready.json'),
                b3_service_sum_s=sum(b-a for a,b in b3), d4_service_sum_s=sum(b-a for a,b in d4),
                workdir=str(root.relative_to(EXPERIMENTS)))


def constraint(base, compare, cap, gain):
    hurdle = Decimal(str(base['unique'])) * (1+Decimal(str(gain)))
    base_t, comp_t = Decimal(str(base['total_s'])), Decimal(str(compare['total_s']))
    required = floor(hurdle*comp_t/base_t)+1
    return dict(min_unique_at_reference_time=required, max_s_full=float(cap*base_t/hurdle),
                added_s_full=float(cap*base_t/hurdle-comp_t),
                added_s_same_yield=float(compare['unique']*base_t/hurdle-comp_t),
                added_s_by_yield={n:float(n*base_t/hurdle-comp_t) for n in range(1,cap+1)},
                full_same_time_gain_pct=(cap*base['total_s']/(base['unique']*compare['total_s'])-1)*100)


def main():
    outputs={}
    seals={}
    for phase in ('confirm','ondemand'):
        config=HISTORY/'config'/f'{phase}.json'
        path=HISTORY/'raw'/f'{phase}-audit.json'
        settings=read(config)
        assert settings['main_baseline']=='fixed'
        panel=read(path)['blocks']
        assert len(panel)==6 and settings['targets_per_block']==8
        seals[phase]={str(p.relative_to(EXPERIMENTS)):digest(p) for p in (path,config)}
        outputs[phase]={}
        for name, record in panel.items():
            base, six=[history(phase,name,arm,record['stats'][arm]) for arm in ('fixed','s0n6g1')]
            cap=3*settings['targets_per_block']
            assert base['generated']==base['slots']==six['slots']==cap and six['generated']==2*cap
            outputs[phase][name]=dict(baseline=base, six_candidate_reference=six, mathematical_cap=cap,
                seed_config=settings['cohorts'][name],
                formal_baseline_clock=constraint(base,base,cap,.10),
                formal_six_clock=constraint(base,six,cap,.10),
                controlled_six_vs_six_clock=constraint(six,six,cap,.10))
    save(ROOT/'raw/feasibility.json',dict(panels=outputs,seals=seals))


if __name__ == '__main__':
    main()
