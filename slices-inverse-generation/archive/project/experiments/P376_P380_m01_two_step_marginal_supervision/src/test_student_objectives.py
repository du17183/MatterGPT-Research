"""Pure tensor CPU tests. No model, optimizer, weight update or dataset access."""
import unittest

import torch
from student_objectives import objective


class Objectives(unittest.TestCase):
    def setUp(self):
        self.h1=torch.tensor([[[.1,.2,.3],[.0,.1,.5],[.3,.4,.0]]],requires_grad=True)
        self.h2=self.h1.detach().clone().requires_grad_()
        self.targets=torch.tensor([[1,2,-100]])
        self.keep=torch.tensor([[True,False,False]])
        self.mask=torch.tensor([[[True,True,False],[True,False,True],[False,False,False]]])
        self.hard=torch.tensor([[1,-100,-100]])

    def test_singleton_and_one_hot_identity(self):
        hard=objective(self.h1,self.targets,self.h2,self.mask,self.keep,hard_targets=self.hard)
        soft=torch.zeros_like(self.h2)
        soft[0,0,1]=1
        kl=objective(self.h1,self.targets,self.h2,self.mask,self.keep,soft_targets=soft)
        self.assertTrue(torch.equal(hard[0],kl[0]))
        g=torch.autograd.grad(kl[0],self.h2)[0]
        self.assertEqual(float(g[0,0,2]),0.)
        self.assertEqual(torch.count_nonzero(g[0,1:]).item(),0)

    def test_invalid_hard_support(self):
        with self.assertRaises(ValueError):
            objective(self.h1,self.targets,self.h2,self.mask,self.keep,hard_targets=torch.tensor([[2,-100,-100]]))

    def test_zero_or_invalid_teacher(self):
        for q in (torch.zeros_like(self.h2),torch.full_like(self.h2,float("nan"))):
            with self.assertRaises(ValueError):
                objective(self.h1,self.targets,self.h2,self.mask,self.keep,soft_targets=q)

    def test_aux_disabled(self):
        t=objective(self.h1,self.targets,self.h2,self.mask,torch.zeros_like(self.keep),hard_targets=self.hard)
        self.assertTrue(torch.equal(t[0],t[1]))
        self.assertFalse(torch.cuda.is_initialized())


if __name__=="__main__":
    unittest.main(verbosity=2)
