"""Compare exact loader outputs and stage clocks on new frozen requests."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'innovation2-cross-wave1/src'))
from audit import compact_trace, read, score

RAW=ROOT/'raw'


def main():
    results={}
    for name,block in read(ROOT/'config/live-seal.json')['rosters'].items():
        pair={}
        traces={}
        cifs={}
        certificate=ROOT/'config'/f'roster-{name}.json'
        assert sha256(certificate.read_bytes()).hexdigest()==block['sha256']
        for arm in ('fixed','load'):
            output=RAW/f'live-{name}-{arm}'
            if not (output/'runtime.json').is_file():
                break
            clocks=read(output/'runtime.json')
            start=clocks['start']
            assert clocks['workers']==6 and clocks['pool_count']==8 and clocks['arm']=='b3'
            model=output.with_name(output.name+'-generate')
            readiness=read(model/'model_ready.json')['ready']
            assert 'RTX 4090' in read(model/'results.json')['device']
            outcomes=[]
            traces[arm]=[]
            cifs[arm]=[]
            for k in range(8):
                pool=output/f'pool_{k:03d}'
                outcomes.append(score(pool))
                q=read(pool/'queue.json')
                assert len(q)==3
                traces[arm].extend(compact_trace(q))
                for entry in read(pool/'evaluation/work/endpoint_records.json'):
                    cifs[arm].append(entry['geometry']['cif_sha256'])
            s=max(r['end'] for r in outcomes if r['end'] is not None)-start
            pair[arm]=dict(**{key:sum(r[key] for r in outcomes) for key in ('valid','unique','joint')},
                           seconds=s, model_ready_s=readiness-start,
                           first_b3_enqueue_s=min(read(f)['enqueue']-start for f in output.glob('pool_*/draw-*.runtime.json')),
                           last_b3_s=max(read(f)['end']-start for f in output.glob('pool_*/draw-*.runtime.json')))
            pair[arm]['rate']=60*pair[arm]['unique']/s
        if len(pair)<2:
            continue
        assert traces['fixed']==traces['load']
        b,a=pair['fixed'],pair['load']
        results[name]=dict(arms=pair,replayed_identical=24,cif_sha_matches=sum(
            old==new for old,new in zip(cifs['fixed'],cifs['load'],strict=True)),
            ready_saved_s=b['model_ready_s']-a['model_ready_s'],
            end_saved_s=b['seconds']-a['seconds'],
            throughput_pct=100*(a['rate']/b['rate']-1))
    (RAW/'audit-live.json').write_text(json.dumps(results,indent=2)+'\n')
    for name,r in results.items():
        print(name,r)


if __name__=='__main__':
    main()
