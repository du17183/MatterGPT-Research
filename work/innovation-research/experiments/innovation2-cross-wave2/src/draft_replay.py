"""Same-random-tape exact draft-match replay on disjoint archived CPU token receipts."""
from collections import Counter, defaultdict
from copy import copy
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT.parent
sys.path.insert(0, str(EXPERIMENTS/'innovation2-cross-domain/src'))
from screen import Grammar, Masks, Prefix, read, snapshot

MAX_DRAFT = 8
ARMS = ('singleton', 'previous_edge', 'global_suffix', 'grammar_suffix', 'edge_state_suffix')


@dataclass
class Trace:
    words: list
    cut: int
    checkpoint: int
    seed: int
    target: str

    @classmethod
    def load(cls, row):
        assert row['status'] in ('EOS', 'LENGTH_LIMIT')
        words = row['slices'].split()
        cut = 1 + next(i for i, token in enumerate(words) if token.isdecimal())
        if row['status'] == 'EOS':
            words.append('<')
        else:
            assert len(words) == 415
        return cls(words, cut, row['seed'], row['sampling_seed'], row['target_id'])


def panels():
    base = EXPERIMENTS/'innovation2-q01-oracle'
    q01 = {block: [[Trace.load(r) for r in read(path)]
                   for path in sorted((base/'raw'/f'block-{block}').glob('pool_*/queue.json'))]
           for block in 'abcdefgh'}
    base = EXPERIMENTS/'innovation2-q07'/'raw'
    q07 = {block: [[Trace.load(r) for r in read(path)['proposals']]
                   for path in sorted((base/f'pilot-{block}-g0-generate'/'proposal-ledger').glob('*.json'))]
           for block in 'abc'}
    assert all(len(block)==8 and all(len(pool)==6 for pool in block) for block in [*q01.values(),*q07.values()])
    ids = [{pool[0].target for groups in panel.values() for pool in groups} for panel in [q01,q07]]
    assert len(ids[0]) == 64 and len(ids[1]) == 24 and ids[0].isdisjoint(ids[1])
    return q01, q07


def clone(state):
    branch = copy(state)
    branch.covered = state.covered.copy()
    branch.keys = state.keys.copy()
    branch.words = state.words.copy()
    return branch


def role_keys(state, history):
    tail = history[-4:]
    group = (state.n, state.phase)
    global_key = ('suffix', tuple(tail))
    grammar_key = ('grammar', group, tuple(tail[-2:]))
    edge_key = ('edge', group, state.u if state.phase in ('second','image') else None,
                state.v if state.phase == 'image' else None, tuple(tail[-3:]))
    default = ('default', group)
    return global_key, grammar_key, edge_key, default


def prefix(trace, grammar):
    instance = Prefix(grammar)
    for word in trace.words[:trace.cut]:
        instance.append(word)
    return instance


def make_memory(blocks, grammar):
    counts = defaultdict(Counter)
    for block in blocks:
        for pool in block:
            for trace in pool:
                state = prefix(trace, grammar)
                history = trace.words[:trace.cut]
                for word in trace.words[trace.cut:]:
                    for key in role_keys(state, history):
                        counts[key][word] += 1
                    state.append(word)
                    history.append(word)
    return {key: tuple(word for word, _ in sorted(row.items(), key=lambda kv: (-kv[1], kv[0])))
            for key,row in counts.items()}


def guess(arm, state, history, cut, masks, memory, grammar):
    legal = masks.allowed_ids(state, 415-len(history))
    if len(legal) == 1:
        return grammar.itos[legal[0]], True
    if arm == 'singleton':
        return None, False
    if arm == 'previous_edge':
        if len(history) - cut + 1 < 6:
            return None, False
        candidate = history[-3]
        return (candidate if grammar.stoi[candidate] in legal else None), False
    suffix, phase, edge, default = role_keys(state, history)
    orders = {
        'global_suffix': (suffix,),
        'grammar_suffix': (phase, default),
        'edge_state_suffix': (edge, phase, default),
    }
    for key in orders[arm]:
        for word in memory.get(key, ()):
            if grammar.stoi[word] in legal:
                return word, False
    return None, False


def replay(trace, arm, k, grammar, masks, memory):
    state = prefix(trace, grammar)
    history = trace.words[:trace.cut]
    index = trace.cut
    counts = Counter()
    while index < len(trace.words):
        branch = clone(state)
        draft_history = history.copy()
        draft = []
        for _ in range(k):
            word, forced = guess(arm, branch, draft_history, trace.cut, masks, memory, grammar)
            if word is None:
                break
            draft.append(word)
            counts['forced_guesses'] += forced
            draft_history.append(word)
            branch.append(word)
            if word == '<':
                break
        # This verifies with the archived sample from the original conditional distribution at
        # each visited position. A different draft token is replaced, using the same target draw.
        counts['rounds'] += 1
        counts['guessed'] += len(draft)
        counts['verified_positions'] += len(draft) + 1
        accepted = 0
        for word in draft:
            if index+accepted == len(trace.words) or trace.words[index+accepted] != word:
                break
            accepted += 1
        counts['accepted'] += accepted
        advance = min(accepted+1, len(trace.words)-index)
        for _ in range(advance):
            actual = trace.words[index]
            assert grammar.stoi[actual] in masks.allowed_ids(state, 415-len(history))
            state.append(actual)
            history.append(actual)
            index += 1
    assert history == trace.words and (state.phase=='ended') == (trace.words[-1]=='<')
    counts['tokens'] = len(history)-trace.cut
    return counts


def aggregate(rows):
    full = sum(r['baseline_batched_rounds'] for r in rows)
    merged = {}
    for arm in rows[0]['arms']:
        saved = sum(r['arms'][arm]['batched_rounds'] for r in rows)
        merged[arm] = dict(batched_rounds=saved, ideal_round_saving_pct=100*(1-saved/full),
                           per_pool_median_saving_pct=median(100*(1-r['arms'][arm]['batched_rounds']
                                              / r['baseline_batched_rounds']) for r in rows),
                           verified_positions=sum(r['arms'][arm]['verified_positions'] for r in rows),
                           accepted=sum(r['arms'][arm]['accepted'] for r in rows),
                           guessed=sum(r['arms'][arm]['guessed'] for r in rows),
                           forced_guesses=sum(r['arms'][arm]['forced_guesses'] for r in rows))
    return dict(pools=len(rows), baseline_batched_rounds=full,
                actual_tokens=sum(r['actual_tokens'] for r in rows), arms=merged)


def evaluate(blocks, corpus, vocab, crossfit):
    grammar = Grammar(vocab['stoi'])
    masks = Masks(grammar)
    rows = []
    for h, pools in blocks.items():
        memory = make_memory([batch for name, batch in corpus.items() if not crossfit or h!=name], grammar)
        for pool in pools:
            total = [len(row.words)-row.cut for row in pool]
            grid = {}
            for arm in ARMS:
                for k in (2, 4, MAX_DRAFT):
                    results = [replay(r, arm, k, grammar, masks, memory) for r in pool]
                    assert [r['tokens'] for r in results] == total
                    grid[f'{arm}_k{k}'] = dict(batched_rounds=max(r['rounds'] for r in results),
                        **{field: sum(r[field] for r in results) for field in
                           ('verified_positions','accepted','guessed','forced_guesses')})
            rows.append(dict(target=pool[0].target, block=h, checkpoint=pool[0].checkpoint,
                             sampling_seed=pool[0].seed, actual_tokens=sum(total),
                             baseline_batched_rounds=max(total), arms=grid))
    return dict(summary=aggregate(rows), per_pool=rows)


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES') == ''
    q01, q07 = panels()
    vocab = read(snapshot)
    results = dict(Q01_crossfit=evaluate(q01, q01, vocab, True),
                   Q07_development=evaluate(q07, q01, vocab, False),
                   grammar_snapshot=sha256(snapshot.read_bytes()).hexdigest())
    (ROOT/'raw/draft-replay.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
    for panel, record in results.items():
        if not isinstance(record, dict):
            continue
        print(panel, record['summary']['baseline_batched_rounds'])
        for name, stats in record['summary']['arms'].items():
            print(name, round(stats['ideal_round_saving_pct'],3), stats['accepted'], stats['guessed'])


if __name__=='__main__':
    main()
