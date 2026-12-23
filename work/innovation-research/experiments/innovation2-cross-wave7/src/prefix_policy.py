"""Policies decide from the original batch prefix before any switched lane is generated."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave4/src'))
from orbit_kernel import choose_permutations, site_block
from edit_kernel import canonical, structure

PROBE=32
NETWORK_ARMS=('exact','pool','unconditional')
SIGNATURES=('ordered','indexed_edges','periodic','type_voltage','quotient_wl',
            'components_rank','recent_edges','degree_profile','endpoint_order','class_counts')
SELECTORS=('anchor_scarcity','no_marginal_class','class_reservation','anchor_collision','single_redundant')
POLICIES=tuple(product(SIGNATURES,SELECTORS))


def edge_prefix(words):
    cut=next(i for i,w in enumerate(words) if w.isdecimal())
    tail=words[cut:cut+(len(words)-cut)//3*3]
    edges=list(zip(tail[::3],tail[1::3],tail[2::3],strict=True))
    return cut,edges


def wl(species, edges):
    labels=list(species)
    adjacent=[[] for _ in species]
    for u,v,_ in edges:
        a,b=int(u),int(v)
        adjacent[a].append(b)
        adjacent[b].append(a)
    for _ in range(2):
        labels=[sha256(repr((old,sorted(labels[i] for i in ns))).encode()).hexdigest()
                for old,ns in zip(labels,adjacent,strict=True)]
    return tuple(sorted(labels))


def signatures(sequence, species):
    cut,edges=edge_prefix(sequence)
    key,components,rank=structure(sequence[:cut+3*len(edges)])
    degrees=Counter(int(v) for u,w,_ in edges for v in (u,w))
    histogram=Counter(tuple(sorted((species[int(a)],species[int(b)]))) for a,b,_ in edges)
    typed=Counter((tuple(sorted((species[int(a)],species[int(b)]))),sum(ch!='o' for ch in v))
                  for a,b,v in edges)
    return dict(ordered=tuple(sequence[cut:]), indexed_edges=key[1] if edges else (),
                periodic=canonical(key)[1] if components else None, type_voltage=tuple(sorted(typed.items())),
                quotient_wl=wl(species,edges), components_rank=(components,rank,len(degrees)),
                recent_edges=tuple(edges[-3:]),
                degree_profile=tuple(sorted((s,degrees[j]) for j,s in enumerate(species))),
                endpoint_order=tuple((a,b) for a,b,_ in edges), class_counts=tuple(sorted(histogram.items())))


def selection(keys, mode):
    anchors=set(keys[:3])
    if mode=='anchor_scarcity':
        return list(range(3,6)) if len(anchors)<3 else []
    if mode=='no_marginal_class':
        return list(range(3,6)) if len(set(keys))<=3 and set(keys)==anchors else []
    if mode=='anchor_collision':
        return [j for j in range(3,6) if keys[j] in anchors]
    assert mode in ('class_reservation','single_redundant')
    seen=set(anchors)
    replaced=[]
    for j in range(3,6):
        if keys[j] in seen:
            replaced.append(j)
        else:
            seen.add(keys[j])
    return replaced if mode=='class_reservation' else replaced[-1:]


def decide(arm, prefixes, grammar, prompt):
    """Never use a complete counterfactual or any reconstruction or property label."""
    headers=[grammar.itos[i] for i in prompt[1:-1]]
    _,species=site_block(headers,grammar)
    options=choose_permutations(species)
    if arm=='unconditional':
        requested=list(range(3,6))
    else:
        keys=[tuple(line[len(headers):]) for line in prefixes]
        if arm=='exact':
            requested=selection(keys,'class_reservation')
        elif arm=='pool':
            quotient=[wl(species,edge_prefix(seq)[1]) for seq in prefixes]
            requested=selection(quotient,'no_marginal_class')
        else:
            raise ValueError(arm)
    chosen={lane:options[lane-3] for lane in requested if lane-3<len(options)}
    return species,chosen


def prefixed(rows, depth=PROBE):
    words=[r['slices'].split() for r in rows]
    cut=next(i for i,w in enumerate(words[0]) if w.isdecimal())
    return [s[:cut+1+depth] for s in words]


def w4_policies(roots):
    """Whole-pool archive outcomes are usable only where the rule selects an actual full arm."""
    scores=defaultdict(Counter)
    details=[]
    for name,pool,ref,view,d4_ref,d4_view,site in roots:
        keys=[signatures(s,site) for s in prefixed(ref)]
        for sig,mode in POLICIES:
            lanes=selection([k[sig] for k in keys],mode)
            # Distinct declaration options are fixed by physical lane.
            options=choose_permutations(site)
            admitted=[j for j in lanes if j-3<len(options)]
            row=scores[sig,mode]
            row.update(pools=1,switch_lanes=len(admitted),known_pools=int(not admitted or len(admitted)==len(options)),
                       mixed_pools=int(bool(admitted) and len(admitted)!=len(options)),
                       avoids_B_loss=int(name=='JVASP-79050' and 4 not in admitted),baseline=d4_ref)
            if len(admitted)==len(options) and options:
                row['exact_gain_on_whole_arm_pools']+=d4_view-d4_ref
            if sig=='ordered' and mode=='class_reservation':
                details.append(dict(target=name,pool=pool,ordinary_selected=d4_ref,old_orbit_selected=d4_view,
                                    original_prefix_classes=len({k[sig] for k in keys}), switched=admitted))
    assert all(r['pools']==24 for r in scores.values())
    return {'|'.join(k):dict(v) for k,v in scores.items()},details
