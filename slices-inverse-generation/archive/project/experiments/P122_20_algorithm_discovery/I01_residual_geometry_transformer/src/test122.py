import copy
import unittest

import numpy as np
import torch
from scipy.linalg import eigvalsh

from data122 import ROOT, audit_p120, jsonlines, save, wrap
from model122 import ARMS, Network, cell_pack, cell_unpack, dataset, loss, pack, torus
from train122 import cell_distance

torch.set_num_threads(1)
EXAMPLE=dict(symbols=["Na","Cl","Na"],F0=[[.01,0.,0.],[.99,.5,.5],[.6,.3,.2]],
             H0=[[4.,0.,0.],[.5,4.2,0.],[.3,.2,3.8]],Y=[[.985,0.,0.],[.02,.5,.5],[.55,.35,.3]],
             HY=[[4.2,0.,0.],[.5,4.,0.],[.2,.3,3.9]],edges=[[0,1,[-1,0,0]],[0,2,[0,0,0]],[1,2,[0,0,0]],[0,0,[1,0,0]]])

class Contract(unittest.TestCase):
    def test_census_and_folds(self):
        self.assertEqual(tuple(audit_p120().values()),(25225,21,3))
        all_=jsonlines(ROOT/"data/aligned.jsonl")
        groups={}
        for r in all_:
            self.assertEqual(groups.setdefault(r["composition"],r["fold"]),r["fold"])
            self.assertEqual(len(r["symbols"]),len(r["label_index_into_query"]))
        self.assertEqual(len(all_),len({r["id"] for r in all_}))

    def test_pack_and_directions(self):
        p=pack(EXAMPLE)
        s=p["pair"]
        self.assertTrue(np.allclose(s[0,1,1:4],-s[1,0,1:4]))
        self.assertAlmostEqual(s[0,0,0],np.log(3),places=6)
        self.assertEqual(p["mask"].sum(),3)
        self.assertAlmostEqual(float(wrap(.99-.01)),-.02)

    def test_spd_and_metric(self):
        x=torch.tensor(cell_pack(np.array(EXAMPLE["H0"])),dtype=torch.float64,requires_grad=True)
        y=torch.tensor(cell_pack(np.array(EXAMPLE["HY"])),dtype=torch.float64)
        h=cell_unpack(x).detach().numpy(); t=cell_unpack(y).numpy()
        self.assertTrue(np.array_equal(np.triu(h,1),np.zeros((3,3))))
        self.assertTrue((np.linalg.eigvalsh(h@h.T)>0).all())
        self.assertAlmostEqual(float(cell_distance(x,y)),
            np.sqrt(np.mean(np.log(eigvalsh(h@h.T,t@t.T))**2)),places=12)
        self.assertTrue(torch.autograd.gradcheck(cell_unpack,(x,)))

    def test_torch_loss_gradient(self):
        b=dataset([EXAMPLE])
        f=(b["f"].double()+.0123).requires_grad_()
        c=b["cell"].double().clone().requires_grad_()
        self.assertTrue(torch.autograd.gradcheck(lambda x,y:loss(x,y,b),(f,c)))

    def test_joint_origin_and_permutation(self):
        a=copy.deepcopy(EXAMPLE)
        p=[2,0,1];q=np.argsort(p)
        for k in ("F0","Y"):
            a[k]=(np.asarray(a[k])[p]+[.123,-.277,.36]).tolist()
        a["symbols"]=[a["symbols"][j] for j in p]
        a["edges"]=[[int(q[i]),int(q[j]),t] for i,j,t in a["edges"]]
        d=dataset([EXAMPLE,a])
        for arm in ARMS:
            model=Network(arm,torch.zeros(6))
            x,h=model(d)
            self.assertTrue(torch.allclose(x[0,:3],x[1,q],atol=3e-6,rtol=3e-6),arm)
            self.assertTrue(torch.allclose(h[0],h[1],atol=3e-6,rtol=3e-6),arm)

    def test_finite_backward_padding_and_equal_parameters(self):
        d=dataset([EXAMPLE])
        sizes=[]
        for arm in ARMS:
            model=Network(arm,torch.zeros(6))
            f,h=model(d)
            j=loss(f,h,d);j.backward()
            self.assertTrue(torch.isfinite(j).item())
            self.assertTrue(all(torch.isfinite(x.grad).all().item() for x in model.parameters()),arm)
            sizes.append(sum(x.numel() for x in model.parameters()))
        self.assertEqual(len(set(sizes)),1)

    def test_off_and_zero_residual(self):
        d=dataset([EXAMPLE])
        model=Network("T_residual_no_edge",torch.zeros(6))
        d_alt=d | dict(pair=torch.randn_like(d["pair"]))
        self.assertTrue(all(torch.equal(a,b) for a,b in zip(model(d),model(d_alt))))
        for head in (model.pos_out,model.lattice_out):
            with torch.no_grad():
                head[-1].weight.zero_();head[-1].bias.zero_()
        f,h=model(d)
        self.assertTrue(torch.equal(f,d["f"]))
        self.assertTrue(torch.equal(h,d["cell"]))

if __name__=="__main__":
    all_=unittest.defaultTestLoader.loadTestsFromTestCase(Contract)
    result=unittest.TextTestRunner(verbosity=2).run(all_)
    save(ROOT/"data/cpu_test.json",dict(passed=result.testsRun-len(result.errors)-len(result.failures),
         tests=result.testsRun,errors=len(result.errors),failures=len(result.failures),gpu_h=0))
    raise SystemExit(not result.wasSuccessful())
