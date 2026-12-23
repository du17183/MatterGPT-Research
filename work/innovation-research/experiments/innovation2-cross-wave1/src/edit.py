"""Frozen-C2 replay, degree-preserving periodic edge exchange and fixed three-slot dispatch."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
EXPS = ROOT.parent
sys.path.insert(0, str(EXPS / 'innovation2-cross-domain/src'))
from screen import (
    Grammar, Masks, Q01, REPO, REF, WAVE, c2_check, read, snapshot,
)
from edit_kernel import choose_source, legal_edits, summarize
from pool_selection import choose

ARMS = ('baseline', 'typed', 'voltage', 'untyped')


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def native_checks(candidates, vocab):
    with TemporaryDirectory(prefix='mattergpt-native-') as tmp:
        ready = Path(tmp) / 'ready.json'
        env = dict(os.environ, CUDA_VISIBLE_DEVICES='', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
        req = json.dumps(dict(id=2, texts=[c['text'] for c in candidates])) + '\n'
        call = subprocess.run([sys.executable, '-B', str(WAVE/'native_cpu.py'), str(REPO), str(REF), str(ready)],
                              input=req, text=True, capture_output=True, check=True, env=env)
        reply = json.loads(call.stdout)
        assert reply['id'] == 2 and read(ready)['stamps'] == vocab['stamps']
        for c, valid in zip(candidates, reply['flags'], strict=True):
            c['native'] = valid


def prepare():
    frozen = read(Q01/'raw/oracle-audit.json')
    vocab = read(snapshot)
    grammar = Grammar(vocab['stoi'])
    masks = Masks(grammar)
    experiment = ROOT/'raw'
    by_block = {k: read(Q01/'config'/f'roster-{k}.json') for k in 'abcdefgh'}
    rosters = {(k, t['structure_group']): (i, t) for k, targets in by_block.items()
               for i, t in enumerate(targets)}
    planning = []
    texts = []
    for prior in frozen['targets']:
        identity, block = prior['target'], prior['block']
        index, target = rosters[block, identity]
        rows = read(Q01/'raw'/f'block-{block}'/f'pool_{index:03d}'/'queue.json')
        assert len(rows) == 6
        cutoff = next(i for i, x in enumerate(target['raw'].split()) if x.isdecimal())
        raw_header = target['raw'].split()[:cutoff]
        forced = raw_header + ['0']
        species = [x for x in raw_header if x in grammar.elements]
        assert all(r['slices'].split()[:len(forced)] == forced for r in rows)
        old = tuple(choose(rows, 3, True, True)[1])
        assert old == tuple(prior['selected']['A3']['order'])
        status = summarize(rows)
        source = choose_source(status, old)
        proposals = {'baseline': []}
        inspected = {}
        for arm in ARMS[1:]:
            records, count = ([], 0) if source is None else legal_edits(
                rows[source], arm, species, forced, {key for key, good in status if good}, grammar, masks, c2_check)
            proposals[arm] = records
            inspected[arm] = count
            texts.extend(records)
        planning.append(dict(identity=identity, block=block, source=source, candidates=proposals,
                             inspected=inspected, original_queue=rows, original_route=old,
                             forced_site_species=species, target_record=target, historical=prior['selected']['A3']))
    native_checks(texts, vocab)
    write(experiment/'roster.json', [p['target_record'] for p in planning])
    for arm in ARMS:
        out = experiment/f'input-{arm}'
        out.mkdir(exist_ok=True)
        for index, plan in enumerate(planning):
            rows = [dict(r) for r in plan['original_queue']]
            proposed = next((r for r in plan['candidates'][arm] if r['native']), None)
            lane = plan['source']
            if proposed:
                rows[lane].update(slices=proposed['text'], tokens=proposed['token_count'],
                                  native_parse=True, proposal_kind=arm)
            route = choose(rows, 3, True, True)[1]
            requests = [dict(rows[i], proposal_draw=i) for i in route]
            write(out/f'pool_{index:03d}.json', dict(requests=requests, metrics=dict(
                start=0.0, source='archived_proposals_plus_offline_edit', gpu_proposals=6,
                edited_lane=lane if proposed else None, route=route)))
            plan.setdefault('passed', {})[arm] = dict(edited=bool(proposed), route=route,
                                                      submitted_edit=bool(proposed and lane in route))
    write(experiment/'edit-plan.json', planning)
    for arm in ARMS:
        print(arm, 'editable', sum(p['passed'][arm]['edited'] for p in planning),
              'admitted', sum(p['passed'][arm]['submitted_edit'] for p in planning))
    print('Triggered compositions', sum(p['source'] is not None for p in planning))


if __name__ == '__main__':
    assert os.environ.get('CUDA_VISIBLE_DEVICES') == ''
    start = perf_counter()
    prepare()
    print('Complete CPU planning wall seconds', perf_counter()-start)
