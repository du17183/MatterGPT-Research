"""Match generation lanes to distinct partially generated periodic graph classes."""
from collections import defaultdict
import math
from pathlib import Path
import sys

PREVIOUS = Path(__file__).resolve().parents[2] / "innovation2-eos-equivalence/src"
sys.path.insert(0, str(PREVIOUS))
from upper import canonical, structure


def class_key(words, head):
    if len(words) == head:
        return tuple(words), ()
    key, components, _ = structure(words)
    if components == 0:
        raise ValueError(f"Partial graph could not be parsed: {words}")
    return canonical(key)


def make_lane(prefix, head, base_token, support):
    group = class_key(prefix[:-2], head)
    classes = defaultdict(list)
    chosen = None
    for word, mass in support:
        target = class_key([*prefix, word], head)
        classes[target].append((word, mass))
        if word == base_token:
            chosen = target
    if chosen is None:
        raise ValueError("Archived original action has no frozen support")
    representatives = {key: max(values, key=lambda x:(x[0] == base_token, x[1], x[0]))
                       for key, values in classes.items()}
    return dict(group=group, chosen=chosen, token=base_token, options=representatives)


def best_matching(lanes):
    """Max cardinality, then minimum changes, then maximum mass among changed actions."""
    states = {0: (0, 0., ())}
    ordered = sorted({key for lane in lanes for key in lane["options"]})
    for key in ordered:
        expanded = dict(states)
        for i, lane in enumerate(lanes):
            if key not in lane["options"]:
                continue
            word, mass = lane["options"][key]
            altered = word != lane["token"]
            delta = math.log(mass) if altered else 0.
            bit = 1 << i
            for used,(unchanged, utility, selected) in states.items():
                if used & bit:
                    continue
                edge = unchanged - int(altered), utility + delta, (*selected, (i, word))
                nxt = used | bit
                if nxt not in expanded or edge[:2] > expanded[nxt][:2]:
                    expanded[nxt] = edge
        states = expanded
    arity, (_, _, chosen) = max(states.items(),key=lambda it:(it[0].bit_count(),*it[1][:2]))
    outputs = [v["token"] for v in lanes]
    for j,t in chosen:
        outputs[j] = t
    return outputs, arity.bit_count()


def coordinate(lanes):
    groups = defaultdict(list)
    for number,lane in enumerate(lanes):
        groups[lane["group"]].append(number)
    outputs = [x["token"] for x in lanes]
    stats = dict(current_classes=0, maximum_classes=0, eligible_groups=0)
    for members in groups.values():
        local = [lanes[i] for i in members]
        current = len({x["chosen"] for x in local})
        best, attainable = best_matching(local) if len(local)>1 else ([local[0]["token"]],1)
        assert attainable >= current
        if attainable > current:
            for idx,word in zip(members,best,strict=True):
                outputs[idx] = word
            stats["eligible_groups"] += 1
        stats["current_classes"] += current
        stats["maximum_classes"] += attainable
    return outputs, stats
