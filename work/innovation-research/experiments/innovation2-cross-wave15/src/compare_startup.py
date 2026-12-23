"""Compare event clocks and matched B3 receipts in the two likelihood arms."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'raw'


def read(p):
    return json.loads(p.read_bytes())


def collect(block,arm):
    path=RAW/f'live-dev-{block}-{arm}'
    if not (path/'runtime.json').exists():
        return None
    gen=path.with_name(path.name+'-generate')
    origin=read(path/'runtime.json')['start']
    model=read(gen/'model_ready.json')['ready']
    validator=read(gen/'validator_ready.json')['ready']
    jobs={}
    for file in path.glob('pool_*/draw-*.runtime.json'):
        runtime=read(file)
        folder=file.with_name(file.name.removesuffix('.runtime.json'))
        r=read(folder/'receipt.json')
        solver=r['stages'][0] if r['stages'] else {}
        clocks={i['stage']:i['seconds'] for i in r['events'] if i['stage'] in ('relax','to_structures')}
        job=dict(start=runtime['start']-origin,end=runtime['end']-origin,enqueue=runtime['enqueue']-origin,
                 wall_s=r['full_wall_s'],process_cpu_s=r['python_cpu_s'],core=runtime['cpu_core'],
                 solver_steps=solver.get('nit'),solver_result=solver.get('x_end_sha'),input=r['input_sha256'],
                 relax=clocks.get('relax'),structure=clocks.get('to_structures'))
        jobs[runtime['request']]=job
    return dict(model_ready=model-origin,validator_ready=validator-origin,
                first_b3=min(r['enqueue'] for r in jobs.values()),
                last_b3=max(r['end'] for r in jobs.values()),jobs=jobs)


def main():
    full=read(RAW/'audit-dev.json')['blocks']
    out={}
    for block in 'abc':
        a,b=(collect(block,name) for name in ('prompt-fit','fused'))
        if a is None or b is None:
            continue
        assert a['jobs'].keys()==b['jobs'].keys()
        if 'dev-'+block in full:
            for arm,details in [('prompt-fit',a),('fused',b)]:
                details['d4_delivered']=full['dev-'+block]['arms'][arm]['seconds']
        for key,old in a['jobs'].items():
            assert old['input']==b['jobs'][key]['input'],(block,key)
        largest=max(a['jobs'],key=lambda key:b['jobs'][key]['wall_s']-a['jobs'][key]['wall_s'])
        out[block]=dict(prompt_fit=a,fused=b,max_wall_expansion=largest)
        print(block,{k:round(a[k]-b[k],3) for k in ('model_ready','validator_ready','first_b3','last_b3')
                     + (('d4_delivered',) if 'd4_delivered' in a else ())})
        print(largest,a['jobs'][largest],b['jobs'][largest])
    (RAW/'startup-attribution.json').write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':
    main()
