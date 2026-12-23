"""W37 candidate enumeration with the optional compatibility gates made explicit."""
from collections import Counter

from crossover import BLOCK_EDGES, Plan, coverage, edges, overlap


def enumerate_splices(rows, cut, used, shape, use_screen):
    """Keep W37 ranking fixed across action arms; turn off rejection only in A1."""
    counters = Counter()
    if len(rows) < 3:
        return [], counters
    keys = {i: edges(w, cut) for i, w in rows.items()}
    plans = []
    for dst, words in rows.items():
        if dst == min(rows) or dst in used or len(words) - cut < 9 * 3:
            continue
        anchor = max((i for i in rows if i < dst),
                     key=lambda i: overlap(keys[dst], keys[i]))
        initial = overlap(keys[dst], keys[anchor])
        counters['receivers_checked'] += 1
        if use_screen and initial < .72:
            counters['near_anchor_reject'] += 1
            continue
        start = len(words) - 3 * BLOCK_EDGES
        base_key, components, rank = shape(words)
        start_cov = coverage(words, cut)
        for donor, donor_words in rows.items():
            if donor in (dst, anchor):
                continue
            for at in (start - 3 * BLOCK_EDGES, start):
                fragment = tuple(donor_words[at:at + 3 * BLOCK_EDGES])
                if len(fragment) != 3 * BLOCK_EDGES:
                    continue
                patched = (*words[:start], *fragment)
                if patched == tuple(words):
                    counters['noop'] += 1
                    continue
                counters['nontrivial_proposals'] += 1
                if use_screen and not start_cov <= coverage(patched, cut):
                    counters['coverage_reject'] += 1
                    continue
                edit_key, new_components, new_rank = shape(patched)
                if use_screen and (not new_components or new_components > components or
                                   new_rank < rank or edit_key == base_key):
                    counters['topology_reject'] += 1
                    continue
                new = edges(patched, cut)
                nearest = max(overlap(new, keys[i]) for i in rows if i != dst)
                gained = initial - nearest
                if use_screen and gained < .06:
                    counters['novelty_reject'] += 1
                    continue
                penalty = (max(0, len(patched[cut:]) // 3 - len(new))
                           - (len(words[cut:]) // 3 - len(keys[dst])))
                score = (gained, int(new_rank - rank), components - new_components,
                         -penalty, -dst, -donor)
                plans.append(Plan(dst, donor, start, at, patched, score))
    plans.sort(key=lambda plan: plan.score, reverse=True)
    counters['shortlisted'] = len(plans)
    return plans, counters


def certify_splice(words, cut, start, mask, phase_state):
    """Reject a malformed tentative fragment before touching any live state."""
    from crossover import certificate
    if any(word not in mask.g.stoi for word in words[start:]):
        return None
    return certificate(words, cut, start, mask, phase_state)
