"""Model timing sensitivity without changing or fusing measured W14 outcomes."""
from collections import defaultdict
from itertools import product
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT.parent/'innovation2-cross-wave14/raw'
LEADS=(.15,.30,.45,.60,.75)
PATTERNS=(*range(1,9),'taper','first_and_last')


def read(p):
    return json.loads(p.read_bytes())


def group(block):
    path=OLD/f'live-dev-{block}-prompt-fit'
    start=read(path/'runtime.json')['start']
    lane=defaultdict(list)
    end={}
    for i in range(8):
        pool=path/f'pool_{i:03d}'
        ev=read(pool/'evaluation_runtime.json')
        if ev['status']=='DELIVERED':
            end[i]=read(pool/'pipeline_result.json')['pools'][0]['delivered']
        for trial in sorted(pool.glob('draw-*.runtime.json')):
            run=read(trial)
            assert run['returncode']==0
            lane[run['cpu_core']].append((i,run['enqueue'],run['start'],run['end']))
    for v in lane.values():
        v.sort(key=lambda x:x[2])
    return start,lane,end


def old_or_new(state,shift):
    start,workers,d4=state
    geom_before=defaultdict(list)
    geom_after=defaultdict(list)
    for jobs in workers.values():
        original_prev=new_prev=start
        for pos,enqueue,began,ended in jobs:
            lag=max(0.,began-max(enqueue,original_prev))
            elapsed=ended-began
            next_start=max(enqueue-shift[pos],new_prev)+lag
            next_end=next_start+elapsed
            geom_before[pos].append(ended)
            geom_after[pos].append(next_end)
            original_prev=ended
            new_prev=next_end
    model=max(next_end-max(geom_before[pos])+max(geom_after[pos]) for pos,next_end in d4.items())-start
    return model


def mask(pattern):
    if isinstance(pattern,int):
        return [int(i<pattern) for i in range(8)]
    if pattern=='taper':
        return [(8-i)/8 for i in range(8)]
    assert pattern=='first_and_last'
    return [int(i in (0,7)) for i in range(8)]


def main():
    states={i:group(i) for i in 'abc'}
    original=read(OLD/'audit-dev.json')
    six=original['pooled']['six']
    arm=original['pooled']['prompt-fit']
    for i,s in states.items():
        assert abs(old_or_new(s,[0]*8)-original['blocks']['dev-'+i]['arms']['prompt-fit']['seconds'])<1e-8
    cap=60*arm['unique']/(1.05*six['rate'])
    records={}
    for mode,lead in product(PATTERNS,LEADS):
        timing={i:old_or_new(s,[lead*m for m in mask(mode)]) for i,s in states.items()}
        pooled=sum(timing.values())
        rate=60*arm['unique']/pooled
        records[f'{mode}|{lead:.2f}']=dict(estimated_complete_seconds=timing,pooled_seconds=pooled,
                                           estimated_throughput_gain_pct=100*(rate/six['rate']-1))
    assert len(records)==50
    result=dict(source='wave14-development-traces',first_pass=arm,reference=six,
                strict_seconds_limit=cap,current_gap=arm['seconds']-cap,policies=records)
    print('full time gap',result['current_gap'])
    for k,v in records.items():
        if v['estimated_throughput_gain_pct']>5:
            print(k,round(v['estimated_throughput_gain_pct'],4))
    (ROOT/'raw/screen.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()
