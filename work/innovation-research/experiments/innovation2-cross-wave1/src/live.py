"""Add at most two certified replacements to the existing split GPU producer."""
import ast
import json
from pathlib import Path
import sys
from time import perf_counter

from edit_kernel import canonical, legal_edits, structure, summarize
from pool_selection import choose, publish

EXPS = Path(__file__).resolve().parents[2]
FROZEN_SPLIT = EXPS/'innovation2-wave8/src/split_device.py'
SNAPSHOT = FROZEN_SPLIT.parents[1]/'config/c2-snapshot.json'
C2_VERIFY = EXPS.parent/'archive/project/experiments/P30_constrained_curriculum/src'
sys.path[:0] = [str(FROZEN_SPLIT.parent), str(C2_VERIFY)]

CONFIG = None


def get_checker():
    global CONFIG
    if CONFIG is None:
        from constraints import Grammar
        from mask30 import Masks, Prefix
        grammar = Grammar(json.loads(SNAPSHOT.read_bytes())['stoi'])
        masks = Masks(grammar)

        def check(words, forced, grammar, masks):
            if words[:len(forced)] != forced or len(words) > 415:
                return False
            state = Prefix(grammar)
            for index, token in enumerate(words, 1):
                if index > len(forced) and grammar.stoi[token] not in masks.allowed_ids(state, 416-index):
                    return False
                state.append(token)
            return grammar.stoi['<'] in masks.allowed_ids(state, 415-len(words))

        CONFIG = grammar, masks, check
    return CONFIG


def possible_alias(rows, route, evaluations):
    if not all(evaluations[i]['eligible'] for i in route):
        return False
    endpoint_multisets = []
    for i in route:
        key, _, _ = structure(rows[i]['slices'].split())
        # Frozen canonical_voltage leaves every ordered site pair unchanged.
        endpoint_multisets.append(tuple((u,v) for u,v,_ in key[1]))
    return len(set(endpoint_multisets)) < len(route)


def route_edit(validator, original, stats, out, j, fast=False):
    assert len(original)==6
    start = perf_counter()
    grammar, masks, c2_check = get_checker()
    evaluations, before, _ = choose(original, 3, True, True)
    proposed = {}
    edited = []
    signatures = summarize(original) if not fast or possible_alias(original, before, evaluations) else None
    if signatures is not None and all(signatures[i][1] for i in before):
        seen = set()
        redundant = []
        for i in before:
            key = signatures[i][0]
            if key in seen:
                redundant.append(i)
            seen.add(key)
        if redundant:
            words = original[before[0]]['slices'].split()
            cut = next(k for k, t in enumerate(words) if t.isdecimal())
            species = [t for t in words[:cut] if t in grammar.elements]
            forced = words[:cut+1]
            known = {key for key, valid in signatures if valid}
            for i in reversed(redundant):
                proposed[i], _ = legal_edits(original[i], 'voltage', species, forced,
                                              known, grammar, masks, c2_check, bounded=fast)
    flat = [edit for options in proposed.values() for edit in options]
    if flat:
        flags = validator.check([single['text'] for single in flat])
        for single, flag in zip(flat, flags, strict=True):
            single['native'] = flag
    new_keys = set()
    rows = [dict(r) for r in original]
    for i, options in proposed.items():
        for option in options:
            if not option['native']:
                continue
            key = canonical(structure(option['text'].split())[0])
            if key in new_keys:
                continue
            new_keys.add(key)
            edited.append(i)
            rows[i].update(slices=option['text'], tokens=option['token_count'],
                           native_parse=True, proposal_kind='joint_voltage')
            break
    stats['edit_s'] = perf_counter()-start
    stats['edits'] = len(edited)
    selected = publish(rows, stats, out, j, 's0n6g1')
    ledger = out/'edit-ledger'
    ledger.mkdir(exist_ok=True)
    (ledger/f'{j:03d}.json').write_text(json.dumps(dict(original=original, original_route=before,
        edited_lanes=edited, proposals=proposed),indent=2)+'\n')
    return selected


def main():
    fast = '--bounded-edit' in sys.argv
    if fast:
        sys.argv.remove('--bounded-edit')
    tree = ast.parse(FROZEN_SPLIT.read_bytes(), filename=str(FROZEN_SPLIT))
    method, = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name=='main']
    body, = [n for n in method.body if isinstance(n, ast.Try)]
    finish, = [n for n in body.body if isinstance(n, ast.FunctionDef) and n.name=='finalize']
    insert, = [i for i,n in enumerate(finish.body) if isinstance(n, ast.Assign)
               and ast.unparse(n.targets[0])=='dest']
    finish.body[insert:insert] = ast.parse('rows = _edit(v, rows, stats, args.out, j)').body
    def edit(validator, rows, stats, out, index):
        return route_edit(validator, rows, stats, out, index, fast=fast)

    exec(compile(ast.fix_missing_locations(tree),str(FROZEN_SPLIT),'exec'),
         dict(__file__=str(FROZEN_SPLIT), __name__='__main__', _edit=edit))


if __name__=='__main__':
    main()
