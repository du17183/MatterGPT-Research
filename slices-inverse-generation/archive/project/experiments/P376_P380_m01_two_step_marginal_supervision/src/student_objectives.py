"""Validated B2/B3 objective building blocks, with no training entrypoint."""
import torch
from torch.nn import functional as F


def objective(main_logits, main_targets, auxiliary_logits, support, aux_valid,
              *, hard_targets=None, soft_targets=None, coefficient=1.0):
    """Choose Gold-path CE or soft KL on explicitly active positions."""
    if (hard_targets is None) == (soft_targets is None):
        raise ValueError("Provide exactly one auxiliary target representation")
    if not 0 <= coefficient <= 1:
        raise ValueError("Expected frozen auxiliary coefficient in [0,1]")
    if not main_targets.ne(-100).any():
        raise ValueError("No active main targets")
    if support.shape != auxiliary_logits.shape or aux_valid.shape != main_targets.shape:
        raise ValueError("Mask shape does not match the historical head layout")
    main = F.cross_entropy(main_logits.float().flatten(0,1),main_targets.flatten(),ignore_index=-100)
    if not aux_valid.any():
        return main, main, main.new_zeros(())
    chosen = auxiliary_logits[aux_valid].float()
    legal = support[aux_valid]
    if not legal.any(dim=-1).all():
        raise ValueError("Empty legal support at active state")
    log_p = F.log_softmax(chosen.masked_fill(~legal,-torch.inf),dim=-1)
    if hard_targets is not None:
        indices = hard_targets[aux_valid]
        if (indices < 0).any() or (indices >= chosen.shape[-1]).any() or not legal.gather(1,indices[:,None]).all():
            raise ValueError("Hard auxiliary target outside legal support")
        aux = -log_p.gather(1,indices[:,None]).mean()
    else:
        q = soft_targets[aux_valid].detach().float()
        if not q.isfinite().all() or (q<0).any() or (q[~legal]!=0).any():
            raise ValueError("Invalid soft target or support mismatch")
        if not torch.allclose(q.sum(-1),torch.ones_like(q[:,0]),atol=1e-6,rtol=0):
            raise ValueError("Invalid soft target normalization")
        positive=q>0
        aux=torch.sum(q[positive]*(q[positive].log()-log_p[positive]))/len(q)
    return main+coefficient*aux, main, aux
