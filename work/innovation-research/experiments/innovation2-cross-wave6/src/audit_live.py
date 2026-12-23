"""Compare three exact startup paths without merging savings across runs."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
PRIOR=ROOT.parent/'innovation2-cross-wave5'
sys.path.insert(0,str(ROOT.parent/'innovation2-cross-wave1/src'))
from audit import compact_trace, read, score

RAW=ROOT/'raw'


def main():
    complete={}
    for name,setup in read(PRIOR/'config/live-seal.json')['rosters'].items():
        roster=PRIOR/'config'/f'roster-{name}.json'
        assert sha256(roster.read_bytes()).hexdigest()==setup['sha256']
        values, traces, hashes = {}, {}, {}
        for arm in ('fixed','native','joint'):
            root=RAW/f'live-{name}-{arm}'
            if not (root/'runtime.json').is_file():
                continue
            runtime=read(root/'runtime.json')
            assert runtime['arm']=='b3' and runtime['workers']==6 and runtime['pool_count']==8
            start=runtime['start']
            generated=root.with_name(root.name+'-generate')
            levels=read(generated/'results.json')
            assert 'RTX 4090' in levels['device']
            native=read(generated/'validator_ready.json')
            assert ('methods' in native)==(arm!='fixed')
            if arm!='fixed':
                assert set(native['methods'])=={'_first_element_index','check_SLICES','convert_graph','from_SLICES'}
            pools=[root/f'pool_{j:03d}' for j in range(8)]
            endpoints=[score(pool) for pool in pools]
            jobs=[r for pool in pools for r in read(pool/'queue.json')]
            assert len(jobs)==24
            traces[arm]=compact_trace(jobs)
            hashes[arm]=[row['geometry']['cif_sha256'] for p in pools
                          for row in read(p/'evaluation/work/endpoint_records.json')]
            end=max(r['end'] for r in endpoints if r['end'] is not None)
            b3=[read(p) for p in root.glob('pool_*/draw-*.runtime.json')]
            values[arm]=dict(**{k:sum(row[k] for row in endpoints) for k in ('valid','unique','joint')},
                seconds=end-start,model_s=read(generated/'model_ready.json')['ready']-start,
                native_s=native['ready']-start,first_b3_enqueue_s=min(row['enqueue'] for row in b3)-start,
                last_b3_s=max(row['end'] for row in b3)-start)
            values[arm]['rate']=values[arm]['unique']*60/values[arm]['seconds']
        if len(values)==3:
            assert traces['fixed']==traces['native']==traces['joint']
            assert hashes['fixed']==hashes['native']==hashes['joint']
            comparison={arm:100*(values[arm]['rate']/values['fixed']['rate']-1) for arm in ('native','joint')}
            complete[name]=dict(arms=values, paired_requests=24, identical_cif_result=24,
                                throughput_pct_vs_fixed=comparison)
    (RAW/'audit-live.json').write_text(json.dumps(complete,indent=2)+'\n')
    for name,row in complete.items():
        print(name,row)


if __name__=='__main__':
    main()
