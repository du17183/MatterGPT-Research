"""Gauge-free per-edge cycle-space tokens for the frozen I03 comparison."""
from pathlib import Path
import sys

import numpy as np
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
P125 = ROOT.parent/"P125_i02_multiedge_neural_learning"
sys.path.insert(0, str(P125/"src"))
from model125 import Net, pack


def incidence(edges, n):
    matrix = np.zeros((n, len(edges)))
    for k, (i, j, _) in enumerate(edges):
        matrix[i, k] -= 1
        matrix[j, k] += 1
    return matrix


def projector(d):
    return np.eye(d.shape[1]) - d.T @ np.linalg.pinv(d@d.T, hermitian=True) @ d


def pack_cycle(r, cycle):
    v = pack(r, True)
    offsets = np.array([t for _, _, t in r["edges"]], dtype=np.float64)
    if cycle:
        p = projector(incidence(r["edges"], len(r["symbols"])))
        q = p@offsets
        leverage = p.diagonal()
    else:
        q = offsets
        leverage = np.ones(len(offsets))
    row = np.column_stack((leverage, q/4, EMAIL_REDACTED(r["H0"])/4))
    directed = np.repeat(row, 2, axis=0)
    directed[1::2, 1:] *= -1
    v["v"] = np.column_stack((v["v"], directed))
    return v


class CycleNet(Net):
    def __init__(self, center, attention=True):
        super().__init__(center, attention=True)
        for layer in self.blocks:
            linear = layer.edge[0]
            layer.edge[0] = nn.Linear(linear.in_features+7, linear.out_features)
