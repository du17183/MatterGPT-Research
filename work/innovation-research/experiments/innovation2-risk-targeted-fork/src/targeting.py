"""One forward-only repair of duplicate successor classes in a flagged pool."""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations

from assignment import class_key


def partition(prefix, word):
    phase = prefix["phase"]
    fixed = prefix["before"][:len(prefix["before"])-phase]
    if phase == 2:
        return (*prefix["before"],word), ()
    end = (int(word),) if phase==0 else tuple(sorted((int(prefix["before"][-1]),int(word))))
    return fixed, end


@lru_cache(maxsize=8192)
def get_class(cut, words, pending):
    return class_key(words,cut), pending


def complete_key(cut, prefix, word):
    graph, pending = partition(prefix,word)
    return get_class(cut,graph,pending)


@lru_cache(maxsize=16384)
def coarse(cut, prefix, pending):
    return tuple(sorted(tuple(sorted((int(prefix[i]),int(prefix[i+1]))))
                        for i in range(cut,len(prefix),3))),pending


def select_changes(cut, lanes):
    candidate_coarse = defaultdict(list)
    for lane in lanes:
        graph, pending = partition(lane,lane["original"])
        candidate_coarse[coarse(cut,graph,pending)].append(lane)
    if all(len(group)<=1 or all(len(lane["support"])==1 for lane in group)
           for group in candidate_coarse.values()):
        return []

    occupied = defaultdict(list)
    for row in lanes:
        occupied[complete_key(cut,row,row["original"])].append(row)
    options = []
    for group in occupied.values():
        ordered = sorted(group,key=lambda r:r["slot"])
        for row in ordered[1:]:
            for word, mass in row["support"]:
                if word==row["original"]:
                    continue
                key = complete_key(cut,row,word)
                if key not in occupied:
                    options.append((row["slot"],word,mass,key))
    if not options:
        return []

    def priority(pick):
        return sum(row[2] for row in pick),tuple((-slot,word) for slot,word,_,_ in pick)

    feasible_pairs = ((a,b) for a,b in combinations(options,2) if a[0]!=b[0] and a[3]!=b[3])
    found = max(feasible_pairs,key=priority,default=None)
    if found is None:
        found = (max(options,key=lambda row:priority((row,))),)
    return [dict(slot=i,assigned=word,mass=weight) for i,word,weight,_ in found]
