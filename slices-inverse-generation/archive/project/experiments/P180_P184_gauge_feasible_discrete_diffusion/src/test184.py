"""Focused reproducible regression checks for encoding, support and append-only solver."""
import itertools
import random
import unittest
import numpy as np
from codec184 import signed, switch, support, expanded, replay_path
from gfs184 import bellman, DBM, OrdinaryIncremental, bounded_enumeration, smt_witness, verify_cycle


class Contract(unittest.TestCase):
    def test_counterexample_fixed_and_extended(self):
        a=((0,1,(-1,0,0)),(0,1,(1,0,0)),(0,2,(0,0,0)),(0,2,(1,0,0)),(0,0,(0,1,0)),(2,2,(0,0,1)))
        a=tuple(sorted(a))
        b,p=expanded(3,a)
        self.assertEqual(tuple(t for u,v,t in b if (u,v)==(0,1)),((0,0,0),(2,0,0)))
        support(3,a,1)
        support(3,b,3)
        replay_path(a,8)
        replay_path(b,8)
        self.assertEqual(switch(b,tuple(tuple(-i for i in v) for v in p)),a)

    def test_tight_bound_and_reversed_edges(self):
        n=20
        # Theta gauge may use the 19-edge path if the spanning tree is chosen
        # with this explicit order; its remaining closing edge winds n times.
        g=tuple((i,i+1,(1,0,0)) for i in range(n-1))+((n-1,0,(1,0,0)),)
        phi=tuple((i,0,0) for i in range(n))
        cycle=switch(g,phi)
        self.assertEqual(cycle[-1][2],(20,0,0))
        self.assertTrue(all(t==(0,0,0) for _,_,t in cycle[:-1]))
        rev=tuple((v,u,tuple(-k for k in t)) for u,v,t in g)
        self.assertEqual(signed(g),signed(rev))
        self.assertIsNotNone(bellman(n,cycle)[0])

    def test_gauge_invariant_and_rejections_transactional(self):
        rng=random.Random(90018)
        for _ in range(40):
            n=3
            order=list(itertools.combinations_with_replacement(range(n),2))
            rows=[(*rng.choice(order),tuple(rng.randint(-2,2) for _ in range(3))) for _ in range(8)]
            prefix=[]
            closure=DBM(n)
            generic=OrdinaryIncremental(n)
            shift=tuple(tuple(rng.randint(-3,3) for _ in range(3)) for _ in range(n))
            for edge in rows:
                state=closure.d.copy()
                nxt=(*prefix,edge)
                yes,cert,_=bellman(n,nxt)
                eq=bellman(n,switch(nxt,shift))[0]
                self.assertEqual(yes is None,eq is None)
                self.assertEqual(closure.add(edge),generic.add(edge))
                self.assertTrue(np.array_equal(closure.d,generic.state.d))
                if yes is not None:
                    prefix.append(edge)
                    self.assertTrue(all(max(map(abs,t))<=1 for _,_,t in switch(prefix,closure.witness())))
                else:
                    self.assertTrue(np.array_equal(state,closure.d))
                    self.assertTrue(verify_cycle(nxt,cert))
            self.assertEqual(smt_witness(n,prefix) is None,bounded_enumeration(n,prefix) is None)

    def test_unknown_and_signed_loop_semantics(self):
        g=((0,0,(-1,0,0)),(0,0,(1,0,0)),(1,2,(0,-2,0)))
        support(3,g,2)
        self.assertEqual(len(signed(g)),3)
        state=DBM(3)
        for e in g:
            self.assertTrue(state.add(e))
        self.assertFalse(state.add((1,1,(2,0,0))))
        with self.assertRaises(ValueError):
            support(3,(*g,g[-1]),2)

if __name__=="__main__":
    unittest.main(verbosity=2)
