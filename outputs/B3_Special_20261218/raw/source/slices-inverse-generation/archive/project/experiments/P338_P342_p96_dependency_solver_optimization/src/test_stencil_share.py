import unittest
import numpy as np
from slices.core import SLICES
from stencil_share import StencilPlan
class Tests(unittest.TestCase):
    def setUp(self):
        self.s=SLICES(relax_model="none")
        self.a=np.random.default_rng(338).normal(size=(10,3))
        self.args=[None]*21
        self.args[7:11]=[10,{},[],[(2,3),(1,2),(4,7),(4,7)]]
        self.args[19]=3
    def test_exact_and_unknown_pair_fallback(self):
        p=StencilPlan(self.s,self.args)
        p.start(np.ones(30))
        m=p.distances(self.a,self.a)
        full=self.s.all_distances(self.a,self.a)
        for i in range(10):
            for j in range(10):self.assertEqual(m[i,j],full[i,j])
    def test_metric_hit_cocycle_miss_and_coords_verified(self):
        p=StencilPlan(self.s,self.args)
        x=np.ones(30);p.start(x)
        m=p.distances(self.a,self.a)
        y=x.copy();y[0]+=1e-8;p.start(y)
        self.assertIs(p.distances(self.a,self.a),m)
        shifted=self.a.copy();shifted[1,0]+=1e-8
        self.assertIsNot(p.distances(shifted,shifted),m)
        y[-1]+=1e-8;p.start(y)
        self.assertIsNot(p.distances(self.a,self.a),m)
if __name__=="__main__":unittest.main(verbosity=2)
