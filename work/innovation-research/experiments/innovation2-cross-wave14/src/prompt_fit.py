"""Diagnostics of how frozen weights score orderings of the same declared atom multiset."""
from statistics import mean, median, pstdev

import torch

FEATURES=('mean_margin','worst_margin','best_margin','typical_margin','margin_spread',
          'head_margin','tail_margin','worst_atom_margin','worst_full_logp','full_logp_gain')


def nll(logits,sites,ids,present):
    """Score only competing declarations of the same residual multiset."""
    probabilities=logits.index_select(-1,ids).masked_fill(~present,-torch.inf).log_softmax(dim=-1)
    restricted=probabilities.gather(-1,sites[...,None]).squeeze(-1)
    whole=logits.log_softmax(dim=-1).gather(-1,ids[sites][...,None]).squeeze(-1)
    return restricted,whole


def compare(restricted,whole):
    before,original=restricted[0],whole[0]
    margins=[mean(cur)-mean(before) for cur in restricted[1:]]
    deltas=[[a-b for a,b in zip(cur,before,strict=True)] for cur in restricted[1:]]
    width=len(before)//2 or 1
    return dict(mean_margin=mean(margins),worst_margin=min(margins),best_margin=max(margins),
                typical_margin=median(margins),margin_spread=pstdev(margins),
                head_margin=mean(mean(row[:width]) for row in deltas),
                tail_margin=mean(mean(row[width:]) for row in deltas),
                worst_atom_margin=min(min(row) for row in deltas),
                worst_full_logp=min(mean(row) for row in whole[1:]),
                full_logp_gain=mean(mean(row)-mean(original) for row in whole[1:]))


def inventory(atom_sequences,element_tokens):
    """Convert ordered atom IDs to local IDs and exact prefix-specific inventories."""
    local={token:i for i,token in enumerate(element_tokens)}
    sites=[]
    available=[]
    for seq in atom_sequences:
        encoded=[local[token] for token in seq]
        sites.append(encoded)
        remaining=[encoded.count(i) for i in range(len(local))]
        records=[]
        for token in encoded:
            records.append([v>0 for v in remaining])
            remaining[token]-=1
        available.append(records)
    return sites,available
