"""Couple edge blocks across both time and lanes without modifying frozen logits."""
import numpy as np

PATTERNS = {
    'coherent': ((0,0,0), (1,1,1)),
    'endpoints': ((0,0,4), (1,1,1)),
    'source_image': ((0,4,0), (1,1,1)),
    'target_image': ((4,0,0), (1,1,1)),
    'staged': ((0,2,4), (1,1,1)),
    'opposite_ends': ((0,0,0), (1,-1,1)),
    'alternating': ((0,2,0), (1,-1,1)),
    'middle_gap': ((0,4,0), (1,-1,-1)),
    'lace': ((0,2,4), (3,3,3)),
    'lace_wide': ((0,3,6), (5,5,5)),
}
COORDINATIONS = ('stagger','independent','late','mirror','sparse')


def coordinated(tape, group, start, seed, pattern, coord):
    """Reorder existing 24 random variates per recipient without extra model calls.

    Each phase has eight draws. The rank-to-time map is a permutation. Its
    independent uniform cyclic shift makes every cell conditionally uniform at
    the window boundary. Dependence within the window changes deliberately.
    """
    window = tape[group, start:start+24]
    if window.shape[1]!=24:
        return window
    offsets, multipliers=PATTERNS[pattern]
    rng=np.random.default_rng(np.random.SeedSequence([seed,start,190367,group[0]]))
    phase_draws=np.arange(8)[:,None]
    origin=int(rng.integers(8))
    result=window.copy()
    stride=max(1,8//len(group))
    for k in range(1,len(group)):
        if coord=='sparse' and k!=1:
            continue
        if coord=='independent':
            rotation=int(rng.integers(8))
        elif coord=='late':
            rotation=origin+k*2
        elif coord=='mirror':
            rotation=origin+k*4
        else:
            rotation=origin+k*stride
        ranks=(phase_draws*np.array(multipliers)+rotation+np.array(offsets))%8
        by_phase=np.sort(window[k].reshape(8,3),axis=0)
        result[k]=np.take_along_axis(by_phase,ranks,axis=0).ravel()
    return result
