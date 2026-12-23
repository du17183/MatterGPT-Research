"""Independent arithmetic reference with signed zero, cancellation, and arbitrary numbering."""
import unittest
from random import Random
import numpy as np
from algebra import OrderedTree

def reference(arcs,paths,adj):
    coordinates=np.zeros((len(paths),3))
    for key,chain in paths.items():
        target=int(key)-1
        for u,v in zip(chain,chain[1:]):
            edge=next(x for x in adj if {u,v}==set(x[:2]))
            vector=arcs[int(edge[2][1:])-1]
            coordinates[target]=coordinates[target]+vector if edge[0]==u else coordinates[target]-vector
    return coordinates

class Tree(unittest.TestCase):
    def test_random_numbering_and_reversed_edges(self):
        rng=Random(337314)
        for n in range(1,41):
            order=rng.sample(range(2,n+1),n-1)
            prior=[1]
            od={1:[1]}
            tree=[]
            data=[]
            for i,v in enumerate(order):
                parent=rng.choice(prior)
                od[v]=od[parent]+[v]
                prior.append(v)
                endpoints=[parent,v]
                rng.shuffle(endpoints)
                tree.append((*map(str,endpoints),f"e{i+1}"))
                data.append([rng.choice([1e20,-1e20,1.,-1.,0.,-0.0,1e-120]) for _ in range(3)])
            rng.shuffle(tree)
            p={str(v):list(map(str,seq)) for v,seq in od.items()}
            arcs=np.asarray(data).reshape(-1,3)
            planned=OrderedTree(n,p,tree)
            self.assertTrue(np.array_equal(planned.lift(arcs).view(np.uint64),reference(arcs,p,tree).view(np.uint64)))
    def test_float_reassociation_can_change_coordinate(self):
        arcs=np.array([[1e20,0,0],[1.,0,0],[-1e20,0,0]])
        p={"1":["1"],"2":["1","2"],"3":["1","2","3"],"4":["1","2","3","4"]}
        tree=[("1","2","e1"),("2","3","e2"),("3","4","e3")]
        planned=OrderedTree(4,p,tree)
        self.assertEqual(planned.lift(arcs)[-1,0],0.)
        self.assertEqual((arcs[0]+arcs[2]+arcs[1])[0],1.)
    def test_parallel_spanning_edges_rejected(self):
        p={"1":["1"],"2":["1","2"]}
        with self.assertRaises(ValueError):
            OrderedTree(2,p,[("1","2","e1"),("2","1","e2")])
    def test_inconsistent_path_prefix_rejected(self):
        p={"1":["1"],"2":["1","2"],"3":["1","3"],"4":["1","2","3","4"]}
        t=[("1","2","e1"),("1","3","e2"),("2","3","e3"),("3","4","e4")]
        with self.assertRaises(ValueError):
            OrderedTree(4,p,t)

if __name__=="__main__":
    unittest.main(verbosity=2)
