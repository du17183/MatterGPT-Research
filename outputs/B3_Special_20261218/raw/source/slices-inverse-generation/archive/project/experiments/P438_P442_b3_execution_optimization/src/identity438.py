"""Check sealed pilot IDs using the project's element-only composition rule."""
import ast
from functools import lru_cache, reduce
from collections import Counter
from math import gcd
from common438 import EX, R, csvs, digest, key, put, read, table
import prepare438 as prep

ELEMENT_SOURCE = EX/'P381_P386_workload_aware_heterogeneous_scheduling/src/common_s01.py'

@lru_cache(maxsize=1)
def elements():
    root = ast.parse(ELEMENT_SOURCE.read_text())
    assignment = next(x for x in root.body if isinstance(x, ast.Assign)
                      and isinstance(x.targets[0],ast.Name) and x.targets[0].id=='ELEMENTS')
    return set(assignment.value.args[0].func.value.value.split())


def comp(raw):
    words = raw.split()
    i = next(i for i,t in enumerate(words) if t.isdecimal())
    values = Counter(x for x in words[:i] if x in elements())
    if not values:
        raise ValueError('no certified element prefix')
    g = reduce(gcd,values.values())
    return ','.join(f'{x}:{n//g}' for x,n in sorted(values.items()))


def audit():
    prep.composition=comp
    blocked, targets, evidence = prep.exclusions()
    # P370's 64-case tiling confirmation is the frozen P352 set, as named in its protocol.
    p370 = EX/'P363_P370_historical_reassessment/manifests/tiling_confirmation.md'
    assert 'same P352 64 roster' in p370.read_text()
    evidence.append(dict(file=str(p370.relative_to(EX.parent)),sha256=digest(p370),type='P370 roster linkage'))
    micro = prep.P437/'manifests/micro_roster.json'
    dev = {r['case_id']:r for r in read(prep.P338/'manifests/development.json')}
    for r in read(micro):
        blocked.add(comp(dev[r['case']]['raw']))
    evidence.append(dict(file=str(micro.relative_to(EX.parent)),sha256=digest(micro),rows=len(read(micro)),type='P437 local probes'))
    evidence.append(dict(file=str(ELEMENT_SOURCE.relative_to(EX.parent)),sha256=digest(ELEMENT_SOURCE),rows=len(elements()),type='element whitelist'))
    rows=[]
    for j in read(R/'manifests/pilot.json'):
        actual = comp(j['raw'])
        rows.append(dict(case=j['id'],composition_before=j['composition'],composition=actual,
                         historical_composition_overlap=actual in blocked, historical_target_overlap=j.get('target') in targets,
                         raw_sha=j['raw_sha'],input_unchanged=key(j['raw'])==j['raw_sha']))
    assert len({r['composition'] for r in rows}) == len(rows)
    assert not any(x['historical_composition_overlap'] or x['historical_target_overlap'] for x in rows)
    assert all(x['input_unchanged'] for x in rows)
    table(R/'manifests/composition_reaudit.csv',rows)
    table(R/'manifests/composition_reaudit_sources.csv',evidence)
    targets.update(r['target'] for r in read(R/'manifests/pilot.json') if r.get('target'))
    return blocked.union(x['composition'] for x in rows), targets


if __name__=='__main__':
    audit()
