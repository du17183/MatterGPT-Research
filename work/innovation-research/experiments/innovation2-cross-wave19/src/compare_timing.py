"""Report paired prompt-route timing, verifying model origin and full clock separately."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'raw'


def read(p):
    return json.loads(p.read_bytes())


def main():
    audit=read(RAW/'audit-dev.json')['blocks']
    out={}
    for block,data in audit.items():
        measurements={}
        for method in ('fused','parallel'):
            path=RAW/f'live-{block}-{method}'
            start=read(path/'runtime.json')['start']
            gen=path.with_name(path.name+'-generate')
            summary=read(gen/'results.json')
            stages=summary['measurements']
            records=[read(r) for r in path.glob('pool_*/draw-*.runtime.json')]
            measurements[method]=dict(weights=summary['weights'],generate_call_s=sum(m['wall_s'] for m in stages),
                model_ready_s=read(gen/'model_ready.json')['ready']-start,
                first_b3_s=min(r['enqueue'] for r in records)-start,
                d4_s=data['arms'][method]['seconds'])
        assert measurements['fused']['weights']==measurements['parallel']['weights']
        fields=('generate_call_s','model_ready_s','first_b3_s','d4_s')
        out[block]=dict(measurements=measurements,
                        saved_seconds={k:measurements['fused'][k]-measurements['parallel'][k] for k in fields})
        print(block,{k:round(s,4) for k,s in out[block]['saved_seconds'].items()})
    (RAW/'timing-audit.json').write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':
    main()
