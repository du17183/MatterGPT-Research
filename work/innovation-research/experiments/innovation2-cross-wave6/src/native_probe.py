"""Compare cold native startup and all admission flags using the same frozen request corpus."""
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
REPO=EXPS.parent
REF=REPO.parents[1]/'slices-inverse-generation'
BASE=EXPS/'innovation2-wave8/src/native_cpu.py'
CANDIDATE=ROOT/'src/slice_native.py'


def read(path):
    return json.loads(path.read_bytes())


def inputs():
    q01=EXPS/'innovation2-q01-oracle/raw'
    q07=EXPS/'innovation2-q07/raw'
    requests=[r['slices'] for f in sorted(q01.glob('block-*/pool_*/queue.json')) for r in read(f)]
    assert len(requests)==384
    extra=[r['slices'] for g in 'abc' for f in sorted(
           (q07/f'pilot-{g}-g0-generate/proposal-ledger').glob('*.json')) for r in read(f)['proposals']]
    assert len(extra)==144
    stress=[]
    for text in requests[::6]:
        words=text.split()
        cut=next(i for i,w in enumerate(words) if w.isdecimal())
        stress.extend((' '.join(words[:-1]), ' '.join(words[:cut]+['999',*words[cut+1:]]),
                       ' '.join(words[:cut]+words[cut:cut+3])))
    return requests+extra+stress, dict(q01=len(requests),q07=len(extra),synthetic_negative_or_short=len(stress))


def compare(entry, texts):
    with TemporaryDirectory(prefix='mattergpt-native-proof-') as d:
        ready=Path(d)/'ready.json'
        env=dict(os.environ, CUDA_VISIBLE_DEVICES='', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                 MPLCONFIGDIR='/tmp/mattergpt-native-proof-mpl')
        command=[sys.executable,'-B',str(entry),str(REPO),str(REF),str(ready)]
        payload='\n'.join(json.dumps(dict(id=i,texts=texts[j:j+6]))
                          for i,j in enumerate(range(0,len(texts),6)))+'\n'
        t=perf_counter()
        raw=subprocess.run(command,input=payload,text=True,capture_output=True,env=env,check=True)
        wall=perf_counter()-t
        receipt=read(ready)
        batches=[json.loads(line) for line in raw.stdout.splitlines()]
        assert [r['id'] for r in batches]==list(range(len(batches)))
        flags=[flag for batch in batches for flag in batch['flags']]
        assert len(flags)==len(texts) and all(type(flag) is bool for flag in flags)
        return dict(ready_s=receipt['ready']-t,wall_s=wall,flags=flags,
                    stamps=receipt['stamps'],reachable=receipt.get('methods'),globals=receipt.get('globals'),
                    dependencies=receipt.get('additional_sources'),accepted=sum(flags))


def main():
    texts,corpus=inputs()
    records=[]
    for repeat, order in enumerate(((BASE,CANDIDATE),(CANDIDATE,BASE))):
        results={entry.name:compare(entry,texts) for entry in order}
        old=results[BASE.name]
        new=results[CANDIDATE.name]
        assert old['stamps']==new['stamps']
        assert old['flags']==new['flags']
        record=dict(repeat=repeat,match=len(texts),ready_saved_s=old['ready_s']-new['ready_s'],
                    old=old,new=new)
        records.append(record)
        print(repeat,record['match'],record['ready_saved_s'],old['wall_s'],new['wall_s'],flush=True)
    report=dict(corpus=corpus,unique_only_for_description=len(set(texts)),copies=len(records),
                median_saved_s=median(r['ready_saved_s'] for r in records),records=records)
    (ROOT/'raw/native-probe.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
