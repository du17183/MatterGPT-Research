"""Run exact identities and smoke-test the I03 architecture."""
import unittest

import numpy as np
import torch
from scipy.linalg import null_space
from cycle126 import CycleNet, incidence, pack_cycle, projector
from test125 import toy
from model125 import batch, loss


class CycleTests(unittest.TestCase):
    def test_identities(self):
        r = toy()
        e = r["edges"]
        d = incidence(e, len(r["symbols"]))
        p = projector(d)
        v = np.asarray([t for _, _, t in e])
        q = null_space(d)
        self.assertEqual(q.shape[1], 2)
        np.testing.assert_allclose(p, q@q.T, atol=1e-13)
        np.testing.assert_allclose(d@p, 0, atol=1e-13)
        np.testing.assert_allclose(p@p, p, atol=1e-13)
        np.testing.assert_allclose(p@v, p@(v-d.T@[[2, 5, 3], [4, -8, 1]]), atol=1e-13)
        np.testing.assert_array_equal(p[2], [0, 0, 1])

    def test_equivariance(self):
        e = toy()["edges"]
        t = np.asarray([u for _, _, u in e])
        p = projector(incidence(e, 2))
        change = [2, 0, 1]
        new_edges = [(1-j, 1-i, -t[k]) for k, (i, j, _) in ((i,e[i]) for i in change)]
        other = projector(incidence(new_edges, 2))
        np.testing.assert_allclose(other@(-t[change]), -(p@t)[change], atol=1e-13)
        np.testing.assert_allclose(other.diagonal(), p.diagonal()[change], atol=1e-13)

    def test_gradient(self):
        for c in (False, True):
            data = batch([pack_cycle(toy(), c)])
            model = CycleNet(torch.zeros(6))
            optimizer = torch.optim.AdamW(model.parameters())
            for _ in range(2):
                optimizer.zero_grad()
                d, p = model(data)
                loss(d, p, data).backward()
                assert all(x.grad is not None and x.grad.isfinite().all() for x in model.parameters())
                optimizer.step()
            self.assertGreater(model.blocks[0].edge[0].weight.grad.abs().sum().item(), 0)


if __name__ == "__main__":
    torch.set_num_threads(1)
    unittest.main()
