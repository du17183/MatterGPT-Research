"""Screen 50 graph triggers and bounded durations against archived D4 identities."""
from collections import Counter,defaultdict
import json
from pathlib import Path

from window import CHECKPOINTS,POLICIES,choose,summaries

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent


def read(p):
    return json.loads(p.read_bytes())


def main():
    q=EXPS/'innovation2-q01-oracle'
    diag={r['target']:r for r in read(EXPS/'innovation2-q07/raw/attribution.json')['targets']}
    stats=defaultdict(Counter)
    per=[]
    for folder in sorted((q/'raw').glob('block-?')):
        for file in sorted(folder.glob('pool_*/queue.json')):
            rows=read(file)
            doc=diag[rows[0]['target_id']]
            truths={(p['i'],p['j']):p['final_pair_match'] for p in doc['pairs']}
            contexts=[r['slices'].split() for r in rows]
            cut=next(i for i,w in enumerate(contexts[0]) if w.isdecimal())
            record={}
            readings={}
            for f in CHECKPOINTS:
                stop=cut+1+f
                readings[f]={i:summaries(x[:stop]) for i,x in enumerate(contexts) if len(x)>stop}
            for name,length in POLICIES:
                key=f'{name}|{length}'
                interventions={}
                prior={}
                for f,obs in readings.items():
                    ranking=choose(obs,prior,name)
                    for j,(i,similarity) in ranking.items():
                        if j not in interventions:
                            extent=min(length,len(contexts[j])-cut-1-f)
                            interventions[j]=dict(start=f,anchor=i,similarity=similarity,observed_tokens=extent,
                                pair=truths[i,j],valid=doc['candidates'][j]['valid'])
                    prior=obs
                stats[key].update(pools=int(bool(interventions)),
                    underfilled_pools=int(bool(interventions) and doc['ceiling']<3),
                    duplicate=sum(x['pair'] is True for x in interventions.values()),
                    distinct=sum(x['pair'] is False for x in interventions.values()),
                    unknown=sum(x['pair'] is None for x in interventions.values()),
                    affected_tokens=sum(x['observed_tokens'] for x in interventions.values()),
                    cutoff_before_8=sum(x['observed_tokens']<8 for x in interventions.values()),
                    known_failures=sum(not x['valid'] for x in interventions.values()))
                record[key]=interventions
            per.append(dict(target=doc['target'],block=doc['block'],oracle=doc['ceiling'],rules=record))
    assert len(per)==64 and len(stats)==50
    (ROOT/'raw/screen.json').write_text(json.dumps(dict(rules=stats,targets=per),indent=2)+'\n')
    for name,v in sorted(((p,v) for p,v in stats.items() if p.endswith('|24')),
                         key=lambda x:(-x[1]['underfilled_pools'], x[1]['distinct'],-x[1]['duplicate'])):
        print(name,dict(v))


if __name__=='__main__':
    main()
