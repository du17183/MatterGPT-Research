"""Evaluate a closed-form cycle-space update using archived periodic edit outcomes."""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WAVE1 = ROOT.parent/'innovation2-cross-wave1'
sys.path.insert(0,str(WAVE1/'src'))
from edit_kernel import POSITIONS, edges_only
from pool_selection import structure


def read(path):
    return json.loads(path.read_bytes())


def design(edges, n):
    m = len(edges)
    incidence = np.zeros((m,n))
    shifts = np.zeros((m,3))
    for i,(u,v,s) in enumerate(edges):
        incidence[i,u] -= 1
        incidence[i,v] += 1
        shifts[i] = [POSITIONS[x] for x in s]
    return incidence, shifts


def gram(incidence, shifts):
    laplace = incidence.T @ incidence
    inverse = np.linalg.pinv(laplace,hermitian=True)
    residual = shifts-incidence @ (inverse @ (incidence.T @ shifts))
    return residual.T @ residual, residual, inverse


def update(incidence, shifts, residual, inverse, original, i, j):
    delta = shifts[j]-shifts[i]
    incidence_difference = incidence[i]-incidence[j]
    leverage = 2-incidence_difference@inverse@incidence_difference
    interaction = residual[i]-residual[j]
    return original + np.outer(interaction,delta) + np.outer(delta,interaction) + leverage*np.outer(delta,delta)


def eigen_distance(g0, g):
    a, b = np.linalg.eigvalsh(g0), np.linalg.eigvalsh(g)
    if min(a[0],b[0]) <= 1e-10:
        return None
    return float(np.linalg.norm(np.log(a)-np.log(b)))


def quartiles(values):
    return np.quantile(values, [0,.25,.5,.75,1]).tolist() if values else []


def edit_rev(original, edited):
    # In the voltage arm the quotient edge order is unchanged. Reordering around
    # the required opening index can be matched with an oriented-edge multiset.
    removed = []
    added = []
    after = edited.copy()
    for i, edge in enumerate(original):
        if edge in after:
            after.remove(edge)
        else:
            removed.append(i)
    for x in after:
        added.append(x)
    assert len(removed)==len(added)==2
    i,j=removed
    x,y=original[i],original[j]
    assert sorted(added)==sorted([(*x[:2],y[2]),(*y[:2],x[2])])
    return i,j


def attached_results():
    results=[]
    for arm,file in [('voltage','edit-plan.json'),('joint_voltage','joint-plan.json')]:
        raw=WAVE1/'raw'
        plans=read(raw/file)
        for path in sorted((raw/f'endpoint-{arm}').glob('*/pipeline_result.json')):
            pool=path.parent
            index=int(pool.name.split('_')[-1])
            plan=plans[index]
            queue=read(pool/'queue.json')
            observed=read(pool/'pools.json')[0]['rows']
            for item, row in zip(queue,observed,strict=True):
                if item.get('proposal_kind')!=arm:
                    continue
                source=plan['original_queue'][item['proposal_draw']]
                _, before=edges_only(source['slices'].split())
                _, after=edges_only(item['slices'].split())
                i,j=edit_rev(before,after)
                n=len(plan['forced_site_species'])
                b,t=design(before,n)
                original,residual,inverse=gram(b,t)
                approx=update(b,t,residual,inverse,original,i,j)
                direct,*_=gram(*design(after,n))
                error=float(np.max(np.abs(approx-direct)))
                assert error<=1e-8,(arm,path,error)
                peers=[r for r in observed if r['valid'] and r['id']!=row['id']]
                distinct=row['valid'] and all(r['e3']!=row['e3'] for r in peers)
                results.append(dict(arm=arm,target=item['target_id'],lane=item['proposal_draw'],
                                    eig_distance=eigen_distance(original,approx),
                                    full_solve_error=error,valid=row['valid'],distinct_in_trio=bool(distinct),
                                    endpoint_joint=row['joint']))
    return results


def clock():
    archived=read(ROOT.parent/'innovation2-cross-domain/raw/cpu-screen.json')
    return {section: {group: ({'saving_s': timing['required_exposed_saving_s'],
                              'exposure_required_pct': 100*timing['required_exposed_saving_s']/
                                                       timing['controlled']['decode_span_s']})
                      for group,timing in groups.items()} for section,groups in archived['timing'].items()}


def main():
    rows=attached_results()
    one_arm={}
    for arm in ('voltage','joint_voltage'):
        same=[r for r in rows if r['arm']==arm]
        one_arm[arm]=dict(n=len(same), valid=sum(r['valid'] for r in same),
                          distinct=sum(r['distinct_in_trio'] for r in same),
                          distinct_distance=quartiles([r['eig_distance'] for r in same
                                                      if r['eig_distance'] is not None and r['distinct_in_trio']]),
                          other_distance=quartiles([r['eig_distance'] for r in same
                                                   if r['eig_distance'] is not None and not r['distinct_in_trio']]),
                          max_error=max(r['full_solve_error'] for r in same))
    (ROOT/'raw/cycle-replay.json').write_text(json.dumps(dict(summary=one_arm,rows=rows,
                                                           clock_readback=clock()),indent=2)+'\n')
    print(json.dumps(one_arm,indent=2))


if __name__=='__main__':
    main()
