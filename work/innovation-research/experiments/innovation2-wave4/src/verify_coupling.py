"""Exact additive interval objective and randomized coupling contract."""
from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np

from coupled_sampling import minimum_collision_shift, stratum_uniforms


def best_shift(p, q):
    """Cross-check the linear formula against all circular interval breakpoints."""
    p, q = p/p.sum(), q/q.sum()
    a, b = p.cumsum(), q.cumsum()
    left_a, left_b = a-p, b-q
    support = (p > 0)&(q > 0)
    a, b, left_a, left_b = (x[support] for x in (a,b,left_a,left_b))
    witness = minimum_collision_shift(p,q)
    shifts = np.remainder(
        np.concatenate(([0, .5, witness], b-a, b-left_a, left_b-a, left_b-left_a)), 1)
    bl = left_b[None,:]-shifts[:,None]
    br = b[None,:]-shifts[:,None]
    # For U in [0,1), U+shift mod 1 belongs to one of two interval copies.
    def overlap(lo, hi):
        return np.maximum(0., np.minimum(a, hi)-np.maximum(left_a, lo)).sum(-1)
    collisions = overlap(bl,br)+overlap(bl+1,br+1)
    assert abs(collisions[2]-collisions.min()) < 1e-10
    return float(witness), float(collisions[2]), float(collisions[1])


def main():
    p = ArgumentParser()
    p.add_argument("output", type=Path)
    args = p.parse_args()
    rng = np.random.default_rng(736009)
    probabilities = np.array([.11,.14,.08,.15,.43,.09])
    lanes = list(range(10))
    n = 14000
    empirical = {"systematic":np.zeros((10,6)), "latin":np.zeros((10,6))}
    collisions = np.zeros(2)
    for i in range(n):
        u = rng.random(10)
        for h, name in enumerate(empirical):
            strat, _ = stratum_uniforms(lanes,i,u,926712,{0:lanes},latin=name=="latin")
            draws = np.searchsorted(probabilities.cumsum(),strat,side="right")
            np.add.at(empirical[name],(lanes,draws),1)
            counts = np.bincount(draws,minlength=6)
            collisions[h] += (counts*(counts-1)).sum()/2
            if name == "systematic":
                assert np.all((counts == np.floor(10*probabilities))|(counts == np.ceil(10*probabilities)))
    k = 10*probabilities
    f = np.floor(k)
    bound = (f*(f-1)/2+(k-f)*f).sum()
    sup = []
    for i in range(500):
        d = int(rng.integers(2,15))
        p1, p2 = rng.dirichlet([.35]*d,size=2)
        if i%4 == 0:
            p1[rng.choice(d,d//2,replace=False)] = 0
            p2[rng.choice(d,d//2,replace=False)] = 0
            p1 /= p1.sum()
            p2 /= p2.sum()
        shift, actual, antithetic = best_shift(p1,p2)
        exact = np.maximum(p1+p2-1,0).sum()
        assert abs(exact-actual) < 1e-10
        assert actual <= antithetic+1e-10
        x = rng.random(2000)
        lane1 = np.searchsorted(p1.cumsum(),x)
        lane2 = np.searchsorted(p2.cumsum(),(x+shift)%1)
        sup.append([actual,antithetic,float(exact),np.mean(lane1==lane2)])
    sup = np.array(sup)
    result = dict(seed=736009, Monte_Carlo_trials=n,
                  lane_marginal_max_absolute_error={k: float(np.abs(y/n-probabilities).max()) for k,y in empirical.items()},
                  ordered_pair_collision_metric="unordered_pairs_with_equal_token",
                  collisions_systematic=float(collisions[0]/n), collisions_latin=float(collisions[1]/n),
                  iid_pairs=float(45*probabilities.dot(probabilities)), systematic_lower_bound=float(bound),
                  shift=dict(heterogeneous_pairs=len(sup), empirical_mean_mc=float(sup[:,3].mean()),
                             selected=float(sup[:,0].mean()), antithetic=float(sup[:,1].mean()),
                             unrestricted=float(sup[:,2].mean())))
    args.output.write_text(json.dumps(result,indent=2)+"\n")


if __name__ == "__main__":
    main()
