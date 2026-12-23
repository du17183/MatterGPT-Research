"""Keep graph anchors while assigning whole future tape windows to other lanes."""
from itertools import combinations

GUARDS=('first2','first3','first4','diverse2','diverse3','heaviest2','rare2',
        'group3','group4','risky1')


def sim(a,b):
    return (a & b).total()/max(1,(a | b).total())


def protect(groups, states, guard):
    active=tuple(sorted(states))
    if guard.startswith('group'):
        return [(g,tuple(g[1:])) for g in groups if len(g)>=int(guard[-1])]
    if guard=='risky1':
        return [(g,tuple(g[-1:])) for g in groups]
    if guard.startswith('first'):
        anchors=set(active[:int(guard[-1])])
    elif guard.startswith('diverse'):
        width=int(guard[-1])
        def within(g):
            return sum(sim(states[i]['quotient'],states[j]['quotient']) for i,j in combinations(g,2))
        anchors=set(min(combinations(active,min(width,len(active))),key=within))
    elif guard=='heaviest2':
        anchors=set(sorted(active,key=lambda i:-len(states[i]['quotient']))[:2])
    else:
        def crowd(i):
            return sum(sim(states[i]['quotient'],states[j]['quotient']) for j in active if i!=j)
        anchors=set(sorted(active,key=crowd)[:2])
    return [(g,tuple(lane for lane in g[1:] if lane not in anchors)) for g in groups
            if any(lane not in anchors for lane in g[1:])]
