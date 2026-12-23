"""Read frozen receipts and run a CPU-only, pre-B3 retrieval compatibility screen."""

from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT.parent
REPO = EXP.parent
REF = REPO.parents[1] / 'slices-inverse-generation'
WAVE = EXP / 'innovation2-wave8' / 'src'
Q01 = EXP / 'innovation2-q01-oracle'
Q07 = EXP / 'innovation2-q07'
Q09 = EXP / 'innovation2-q09'
HISTORY = EXP / 'innovation2-routing-confirm' / 'raw'
RANDOM_SEEDS = tuple(range(744101, 744109))

sys.path[:0] = [str(EXP / name / 'src') for name in (
    'innovation2-routing-ablation', 'innovation2-routing-diverse-select')]
from check_c2 import Grammar, Masks, Prefix, snapshot
from pool_selection import structure


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open('rb') as handle:
        return sha256(handle.read()).hexdigest()


def opportunity(oracle, attribution):
    analyses = []
    trigger = Counter()
    for pool, diag in zip(oracle['targets'], attribution['targets'], strict=True):
        assert pool['target'] == diag['target']
        records = pool['combinations']
        assert len(records) == 20
        assert {tuple(sorted(r['order'])) for r in records} == set(combinations(range(6), 3))
        current, ceiling = pool['selected']['A3'], max(r['d4_unique'] for r in records)
        assert ceiling == diag['ceiling'] and current['d4_unique'] == diag['a3']
        assert all(r['d4_unique'] == r['unique'] and r['metric_errors'] == 0 for r in records)
        for row in diag['candidates']:
            warning = row['components'] != 1 or row['rank'] != 3
            trigger['risk' if warning else 'no_risk', 'pass' if row['valid'] else 'fail'] += 1
        valid = sum(row['valid'] for row in diag['candidates'])
        selected_bad = sum(not diag['candidates'][i]['valid'] for i in current['order'])
        analyses.append(dict(target=pool['target'], valid=valid, a3=current['d4_unique'],
                             oracle=ceiling, shortage=3-min(3, valid),
                             repeat=min(3, valid)-ceiling, selected_bad=selected_bad,
                             route=ceiling-current['d4_unique']))
    total = {k: sum(row[k] for row in analyses) for k in ('valid', 'a3', 'oracle', 'shortage',
                                                        'repeat', 'selected_bad', 'route')}
    total.update(compositions=len(analyses), combinations=sum(len(p['combinations']) for p in oracle['targets']),
                 development_gain_needed=(105 * total['a3'] + 99) // 100 - total['a3'])
    assert total['shortage'] + total['repeat'] + total['route'] == 3 * len(analyses) - total['a3']
    return dict(totals=total, topology_warning={f'{a}_{b}': n for (a, b), n in sorted(trigger.items())},
                per_composition=analyses)


def union_duration(intervals, start, end):
    cursor = start
    duration = 0.0
    for a, b in sorted(intervals):
        left, right = max(a, cursor), min(b, end)
        if right > left:
            duration += right - left
            cursor = right
    return duration


def clock(group, panel, arm):
    run = HISTORY / f'{panel}-{group}-{arm}'
    generation = run.with_name(run.name + '-generate')
    start = read(run / 'runtime.json')['start']
    deliveries = [row for path in sorted(run.glob('pool_*/pipeline_result.json'))
                  for row in read(path)['pools']]
    finish = max(row['delivered'] for row in deliveries)
    n = sum(row['unique_reasonable'] for row in deliveries)
    measurements = read(generation / 'results.json')['measurements']
    assert len(measurements) == 8 and 0 < len(deliveries) <= 8
    assert len(list(run.glob('pool_*/draw-*.runtime.json'))) == 24
    decode = union_duration([(m['start'], m['end']) for m in measurements], start, finish)
    return dict(unique=n, seconds=finish-start, pools_with_delivery=len(deliveries), decode_span_s=decode,
                capture_sum_s=sum(m['capture_s'] for m in measurements))


def timing():
    out = {}
    for panel, groups in [('confirm', 'abcdef'), ('ondemand', 'ghijkl')]:
        table = {}
        for group in groups:
            base = clock(group, panel, 'fixed')
            six = clock(group, panel, 's0n6g1')
            t, n, d = (six[k] for k in ('seconds', 'unique', 'decode_span_s'))
            threshold = n * base['seconds'] / (1.10 * base['unique'])
            def gain(seconds):
                return 100 * (n * base['seconds'] / (base['unique'] * seconds) - 1)
            table[group] = dict(baseline=base, controlled=six, time_cap_same_yield_s=threshold,
                                gain_at_recorded_time_pct=gain(t),
                                optimistic_half_decode_pct=gain(t-d/2),
                                optimistic_zero_decode_pct=gain(t-d),
                                required_exposed_saving_s=max(0, t-threshold),
                                full_yield_receipt_cap_s=24*base['seconds']/(1.10*base['unique']))
        out[panel] = table
    return out


def role_map(source, target):
    mapping = {e: e for e in sorted(source.keys() & target.keys()) if source[e] == target[e]}
    for count in sorted(set(source.values())):
        a = sorted(e for e in source.keys()-mapping.keys() if source[e] == count)
        b = sorted(e for e in target.keys()-mapping.values() if target[e] == count)
        mapping.update(zip(a, b, strict=True))
    return mapping


def c2_check(words, forced, grammar, masks):
    if words[:len(forced)] != forced or len(words) > 415:
        return False
    state = Prefix(grammar)
    for index, token in enumerate(words, 1):
        if index > len(forced) and grammar.stoi[token] not in masks.allowed_ids(state, 416-index):
            return False
        state.append(token)
    return grammar.stoi['<'] in masks.allowed_ids(state, 415-len(words))


def quotient_signature(species, edges):
    """Permutation-invariant multiset of two rounds of colored multigraph WL."""
    labels = species
    adj = [[] for _ in labels]
    for a, b, _ in edges:
        adj[a].append(b)
        adj[b].append(a)
    for _ in range(2):
        labels = [sha256(repr((label, sorted(labels[k] for k in neighbors))).encode()).hexdigest()
                  for label, neighbors in zip(labels, adj, strict=True)]
    return sha256(repr(sorted(labels)).encode()).hexdigest()


def retrieval(oracle, opp, vocab):
    grammar = Grammar(vocab['stoi'])
    masks = Masks(grammar)
    training_path = Q09 / 'data/D20000_reencoding_candidate_rows.json'
    buckets = defaultdict(list)
    for row in read(training_path):
        words = [grammar.itos[i] for i in row['ids']]
        cut = next(i for i, token in enumerate(words) if token.isdecimal())
        sites = [token for token in words[:cut] if token in grammar.elements]
        counts = Counter(sites)
        assert len(sites) == row['nodes']
        assert words[-1] == '<'
        buckets[tuple(sorted(counts.values()))].append((row['group'], row['energy'], sites, counts, words[cut:-1]))

    queries = []
    texts = []
    rosters = {(name, row['structure_group']): (number, row)
               for name in 'abcdefgh' for number, row in
               enumerate(read(Q01 / 'config' / f'roster-{name}.json'))}
    for pool, loss in zip(oracle['targets'], opp['per_composition'], strict=True):
        number, target = rosters[pool['block'], pool['target']]
        queue = read(Q01 / 'raw' / f'block-{pool["block"]}' / f'pool_{number:03d}' / 'queue.json')
        # The forced conditioning prefix is verified against the historical submissions.
        words = target['raw'].split()
        cut = next(i for i, token in enumerate(words) if token.isdecimal())
        header, forced = words[:cut], words[:cut+1]
        assert forced[-1] == '0' and all(r['slices'].split()[:len(forced)] == forced for r in queue)
        species = [token for token in header if token in grammar.elements]
        counts = Counter(species)
        # Matching absolute site multiplicities and a different element-count map
        # excludes the exact reduced formula without using a test structure.
        compatible = [r for r in buckets[tuple(sorted(counts.values()))] if r[3] != counts]
        def order(row):
            same_roles = sum(count for el, count in row[3].items() if counts.get(el) == count)
            return -same_roles, abs(row[1]-target['property']), row[0]
        arms = {'role_and_energy': sorted(compatible, key=order)[:3]}
        for seed in RANDOM_SEEDS:
            def control(row):
                return sha256(f'{seed}:{pool["target"]}:{row[0]}'.encode()).digest(), row[0]
            arms[f'hash_random_{seed}'] = sorted(compatible, key=control)[:3]
        comparisons = {}
        observed = set()
        for candidate, outcome in zip(queue, pool['outcomes'], strict=True):
            if outcome == 'UNIQUE_CIF':
                key, _, _ = structure(candidate['slices'].split())
                observed.add(quotient_signature(species, key[1]))
        for name, donors in arms.items():
            attempts = []
            for gid, energy, donor_sites, donor_counts, tail in donors:
                mapping = role_map(donor_counts, counts)
                remaining = defaultdict(list)
                for index, element in reversed(list(enumerate(species))):
                    remaining[element].append(index)
                index_map = [remaining[mapping[e]].pop() for e in donor_sites]
                edges = [(index_map[int(a)], index_map[int(b)], v)
                         for a, b, v in zip(tail[::3], tail[1::3], tail[2::3], strict=True)]
                edges.sort(key=lambda edge: edge[0] != 0)
                words = header + [str(value) for edge in edges for value in edge]
                passes = c2_check(words, forced, grammar, masks)
                graph_key, components, rank = structure(words)
                signature = quotient_signature(species, graph_key[1]) if components else None
                attempt = dict(group=gid, donor_energy=energy, mapping=mapping, words=' '.join(words),
                               c2=passes, components=components, rank=rank, signature=signature,
                               outside_observed_quotient=signature is not None and signature not in observed,
                               native=False)
                if passes:
                    texts.append(attempt)
                attempts.append(attempt)
            comparisons[name] = attempts
        queries.append(dict(target=pool['target'], compatible_cross_composition_rows=len(compatible),
                            observed_valid_quotient_classes=len(observed), oracle=loss['oracle'],
                            duplicate_shortage=loss['repeat'], comparisons=comparisons))

    with TemporaryDirectory(prefix='mattergpt-retrieval-cpu-') as scratch:
        ready = Path(scratch) / 'ready.json'
        requests = json.dumps(dict(id=1, texts=[a['words'] for a in texts])) + '\n'
        env = dict(os.environ, CUDA_VISIBLE_DEVICES='', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
        receipt = subprocess.run([sys.executable, '-B', str(WAVE / 'native_cpu.py'), str(REPO),
                                  str(REF), str(ready)], input=requests, text=True,
                                 capture_output=True, env=env, check=True)
        verdict = json.loads(receipt.stdout)
        assert verdict['id'] == 1 and read(ready)['stamps'] == vocab['stamps']
        for attempt, valid in zip(texts, verdict['flags'], strict=True):
            attempt['native'] = valid

    summary = {}
    for split, cohort in [('all_development', queries),
                          ('historical_oracle_below_three', [q for q in queries if q['oracle'] < 3]),
                          ('historical_duplicate_shortage', [q for q in queries if q['duplicate_shortage'] > 0])]:
        summary[split] = dict(compositions=len(cohort), has_cross_formula_donor=sum(
            q['compatible_cross_composition_rows'] > 0 for q in cohort), arms={})
        for name in queries[0]['comparisons']:
            results = Counter()
            for q in cohort:
                unseen = set()
                for attempt in q['comparisons'][name]:
                    eligible = attempt['c2'] and attempt['native'] and attempt['components'] == 1 and attempt['rank'] == 3
                    results.update(attempts=1, c2=int(attempt['c2']), eligible=int(eligible))
                    if eligible and attempt['outside_observed_quotient']:
                        unseen.add(attempt['signature'])
                results.update(compositions_with_unseen_quotient=int(bool(unseen)),
                               matched_duplicate_slots_proxy=min(q['duplicate_shortage'], len(unseen)))
            summary[split]['arms'][name] = dict(results)
        random = [summary[split]['arms'][f'hash_random_{s}'] for s in RANDOM_SEEDS]
        spreads = {}
        for key in random[0]:
            values = [row[key] for row in random]
            spreads[key] = dict(min=min(values), median=median(values), max=max(values))
        summary[split]['hash_random_range'] = spreads
    return dict(summary=summary, rows=queries, vocabulary_sha256=digest(snapshot),
                training_asset_sha256=digest(training_path))


def main():
    if os.environ.get('CUDA_VISIBLE_DEVICES') != '':
        raise RuntimeError('Run with CUDA_VISIBLE_DEVICES empty for the CPU audit')
    oracle_path = Q01 / 'raw/oracle-audit.json'
    diagnostic_path = Q07 / 'raw/attribution.json'
    oracle = read(oracle_path)
    opp = opportunity(oracle, read(diagnostic_path))
    print('Frozen Q01 opportunities', opp['totals'], flush=True)
    out = dict(inputs=dict(q01=digest(oracle_path), q07=digest(diagnostic_path)),
               opportunities=opp, timing=timing(), retrieval=retrieval(oracle, opp, read(snapshot)))
    (ROOT / 'raw' / 'cpu-screen.json').write_text(json.dumps(out, indent=2, ensure_ascii=False)+'\n')
    for cohort, stats in out['retrieval']['summary'].items():
        print(cohort, stats['compositions'], stats['arms']['role_and_energy'], stats['hash_random_range'])


if __name__ == '__main__':
    main()
