"""CPU admission tests for the pairing and matched neural interface."""
from copy import deepcopy
import sys
import unittest

import numpy as np
import torch

from model125 import Net, batch, cell, loss, pack
from prep125 import DATA, I01, journal

torch.set_num_threads(1)


def toy():
    return dict(symbols=["Na", "Cl"], F0=[[0.15, 0.2, 0.3], [.6, .4, .2]],
                H0=[[4, 0, 0], [.3, 5, 0], [.1, .2, 6]],
                edges=[(0, 1, [0, 0, 0]), (0, 1, [-1, 0, 0]), (1, 1, [0, 0, 1])],
                Y=[[.1, .15, .25], [.65, .45, .25]], HY=[[4.1, 0, 0], [.3, 5, 0], [.1, .2, 6]])


class Interface(unittest.TestCase):
    def test_switch_preserves_edge_geometry(self):
        x = toy()
        y = deepcopy(x)
        k = np.array([[2, -3, -2], [1, 0, 3]])
        y["F0"] = np.asarray(y["F0"]) + k
        y["edges"] = [(i, j, t+k[i]-k[j]) for i, j, t in y["edges"]]
        # Geometry is gauge invariant. Offset components use the certified native chart.
        np.testing.assert_allclose(pack(x, True)["v"][:, [1,2,3,4,5,10,11,12]],
                                   pack(y, True)["v"][:, [1,2,3,4,5,10,11,12]], atol=1e-14)

    def test_directed_edges_include_self_images(self):
        data = pack(toy(), True)
        np.testing.assert_array_equal(data["e"], [[0, 1, 0, 1, 1, 1], [1, 0, 1, 0, 1, 1]])
        np.testing.assert_allclose(data["v"][::2, 1:4], -data["v"][1::2, 1:4])
        np.testing.assert_allclose(data["v"][4:, 7:10], [[0, 0, .25], [0, 0, -.25]])

    def test_no_multiedge_compression(self):
        sym, full = pack(toy(), False), pack(toy(), True)
        self.assertEqual(full["e"].shape[1], 6)
        self.assertEqual(sym["e"].shape[1], 3)
        for k, e in enumerate(sym["e"].T):
            mask = (full["e"].T == e).all(1)
            np.testing.assert_allclose(sym["v"][k], full["v"][mask].mean(0))
            self.assertAlmostEqual(full["w"][mask].sum(), 1.)

    def test_batch_has_no_cross_edges(self):
        item = pack(toy(), True)
        b = batch([item, item])
        self.assertTrue(torch.equal(b["e"][:, :6]+2, b["e"][:, 6:]))
        self.assertTrue(torch.equal(b["g"][b["e"][0]], b["g"][b["e"][1]]))
        model = Net(torch.zeros(6)).eval()
        with torch.no_grad():
            for p in model.parameters():
                p.add_(0.01)
            x, c = model(b)
            xe, ce = model(batch([item]))
        torch.testing.assert_close(x[:2], xe, atol=1e-6, rtol=0)
        torch.testing.assert_close(c[:1], ce, atol=1e-6, rtol=0)

    def test_targets_do_not_influence_prediction(self):
        row = toy()
        alternative = toy()
        alternative["Y"] = [[1000., 1000., 1000.], [12., -13., 50.]]
        alternative["HY"] = (15*np.eye(3)).tolist()
        model = Net(torch.zeros(6))
        b = batch([pack(row, True)])
        oa = model(b)
        ob = model(batch([pack(alternative, True)]))
        self.assertTrue(all(torch.equal(a, z) for a, z in zip(oa, ob, strict=True)))
        self.assertTrue(torch.equal(oa[0], torch.zeros_like(oa[0])))
        self.assertTrue(torch.equal(oa[1], b["c"]))

    def test_gradient_and_positive_cell(self):
        for attention in (False, True):
            for full in (False, True):
                model = Net(torch.zeros(6), attention=attention)
                data = batch([pack(toy(), full), pack(toy(), full)])
                opt = torch.optim.AdamW(model.parameters(), lr=.005)
                for _ in range(2):
                    opt.zero_grad()
                    d, p = model(data)
                    assert torch.all(torch.linalg.eigvalsh(cell(p) @ cell(p).transpose(-1, -2)) > 0)
                    loss(d, p, data).backward()
                    assert all(x.grad is not None and x.grad.isfinite().all() for x in model.parameters())
                    opt.step()
                self.assertGreater(model.blocks[0].edge[0].weight.grad.abs().sum().item(), 0)


class Dataset(unittest.TestCase):
    @unittest.skipUnless("--with-data" in sys.argv, "preparation in progress")
    def test_split_and_data(self):
        rows = journal(DATA/"pairs.jsonl")
        hold = journal(DATA/"reserve_i03.jsonl")
        embargo = [r for r in journal(I01/"data/aligned.jsonl") if r["fold"] == "test"]
        folds = {k: [r for r in rows+hold if r["fold"] == k] for k in ("train", "calibration", "test", "reserve")}
        self.assertGreaterEqual(len(folds["test"]), 96)
        self.assertEqual(len({r["id"] for r in rows+hold}), len(rows+hold))
        for key in ("e2", "raw_sha", "cif_sha", "composition"):
            self.assertFalse(set(r[key] for r in folds["test"]) & set(r[key] for r in embargo if key in r))
            for i, a in enumerate(folds):
                for b in list(folds)[i+1:]:
                    self.assertFalse({r[key] for r in folds[a]} & {r[key] for r in folds[b]}, (a, b, key))
        for r in rows+hold:
            self.assertGreater(np.linalg.det(r["H0"]), 0)
            self.assertGreater(np.linalg.det(r["HY"]), 0)
            for (_, _, raw), (i, j, offset) in zip(r["raw_edges"], r["edges"], strict=True):
                k = np.array(r["native_offset"], dtype=int)
                np.testing.assert_array_equal(offset, raw+k[i]-k[j])
            self.assertEqual(sorted(r["label_index_into_query"]), list(range(len(r["symbols"]))))


if __name__ == "__main__":
    unittest.main(argv=[x for x in sys.argv if x != "--with-data"])
