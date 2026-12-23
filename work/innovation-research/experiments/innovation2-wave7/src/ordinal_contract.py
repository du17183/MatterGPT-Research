"""Exact-rational test of causal, reflected arithmetic intervals."""
from argparse import ArgumentParser
from fractions import Fraction
from itertools import product
from pathlib import Path
from random import Random
import json


def check():
    rng=Random(303317)
    cases=0
    groups=0
    for _ in range(120):
        branches={}
        rank={}
        flip={}
        for depth in range(4):
            for prefix in product(range(3),repeat=depth):
                p=[rng.randrange(1,20) for _ in range(3)]
                branches[prefix]=[Fraction(c,sum(p)) for c in p]
                rank[prefix]=rng.sample(list(range(3)),3)
                flip[prefix]=bool(rng.randrange(2))
        def intervals(prefix=(),start=Fraction(0),stop=Fraction(1),r=False):
            if len(prefix)==4:
                yield prefix,start,stop
                return
            r=r^flip[prefix]
            q=branches[prefix]
            w=stop-start
            cursor=0
            for j in rank[prefix]:
                a,b=cursor,cursor+q[j]
                if r:
                    lo,hi=stop-w*b,stop-w*a
                else:
                    lo,hi=start+w*a,start+w*b
                yield from intervals(prefix+(j,),lo,hi,r)
                cursor=b
        leaf=sorted(intervals(),key=lambda z:z[1])
        assert leaf[0][1]==0 and leaf[-1][2]==1
        assert all(a[2]==b[1] for a,b in zip(leaf,leaf[1:]))
        for seq,a,b in leaf:
            mass=Fraction(1)
            for i,j in enumerate(seq):
                mass*=branches[seq[:i]][j]
            assert b-a==mass
            cases+=1
        shift=Fraction(rng.randrange(1,100),101)
        u=[(Fraction(i)+shift)/13 for i in range(13)]
        for _,a,b in leaf:
            count=sum(a<=x<b for x in u)
            scaled=13*(b-a)
            assert abs(count-scaled)<1 or count==scaled
            groups+=1
    return dict(random_trees=120,terminal_intervals=cases,grid_count_checks=groups,
                branch_order="prefix-dependent and optionally reflected",errors=0)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("output",type=Path)
    x=p.parse_args()
    x.output.write_text(json.dumps(check(),indent=2)+"\n")
