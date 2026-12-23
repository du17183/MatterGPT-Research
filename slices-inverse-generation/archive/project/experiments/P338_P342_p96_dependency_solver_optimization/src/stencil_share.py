"""Dependency-certified stage-2 geometry operand reuse under the frozen scalar objective."""
from collections import OrderedDict,Counter
import numpy as np

class Submatrix:
    """Consumer-exact view. Unknown pairs trigger original full matrix computation."""
    def __init__(self,coords,slots,values,reference):
        self.coords=np.array(coords,copy=True)
        self.values=values
        self.slots=slots
        self.reference=reference
        self.full=None
    def __getitem__(self,key):
        try:return self.values[self.slots[key]]
        except (KeyError,TypeError):
            if self.full is None:self.full=self.reference(self.coords,self.coords)
            return self.full[key]

class StencilPlan:
    """Node projection and distance sets depend on cocycle coordinates, but not metric x[:k]."""
    def __init__(self,decoder,args,plan=None,mode="partition"):
        self.d=decoder
        self.plan=plan
        self.n=args[7]
        self.path,self.spanning=args[8:10]
        self.k={1:1,21:2,22:2,23:2,3:3}[args[19]]
        pairs=list(dict.fromkeys(map(tuple,args[10])))
        ij=np.array(pairs,dtype=np.intp).reshape(-1,2)
        self.u,self.v=ij.T
        self.slots={j:i for i,j in enumerate(pairs)}
        self.original_pos=decoder.get_coordinates
        self.original_dist=decoder.all_distances
        self.mode=mode
        self.cache=OrderedDict()
        self.n_calls=Counter()
        self.current=None
        self.verified=False
        self.valid=True
    def start(self,point):
        self.current=point[self.k:].tobytes()
        if not np.isfinite(point).all():self.current=None
    def bucket(self):
        if self.current is None or self.mode=="sparse":return {}
        value=self.cache.setdefault(self.current,{})
        self.cache.move_to_end(self.current)
        # Stencil base + a few recent arguments. Only bytes match, no epsilon comparison.
        if len(self.cache)>8:self.cache.popitem(last=False)
        return value
    def coordinate(self,a,n,path,span):
        if not self.valid or self.path is not path or self.spanning is not span:
            return self.original_pos(a,n,path,span)
        self.n_calls["coordinate_calls"]+=1
        bucket=self.bucket()
        if self.mode!="sparse" and "coords" in bucket:
            self.n_calls["coords_reused"]+=1
            return bucket["coords"]
        ans=self.plan.lift(a) if self.plan is not None else self.original_pos(a,n,path,span)
        if self.mode!="sparse":bucket["coords"]=ans
        return ans
    def distances(self,a,b):
        if not self.valid or a is not b or a.shape!=(self.n,3) or not np.isfinite(a).all():
            return self.original_dist(a,b)
        self.n_calls["distance_calls"]+=1
        bucket=self.bucket()
        old=bucket.get("distance")
        if old is not None and np.array_equal(old.coords.view(np.uint64),a.view(np.uint64)):
            self.n_calls["distances_reused"]+=1
            return old
        d=np.sum((a[self.u]-a[self.v])**2,axis=-1)**.5
        if not self.verified:
            self.verified=True
            ref=self.original_dist(a,b)
            if not np.array_equal(d.view(np.uint64),ref[self.u,self.v].view(np.uint64)):
                self.valid=False
                self.n_calls["semantic_fallback"]+=1
                return ref
        ans=Submatrix(a,self.slots,d,self.original_dist)
        if self.mode!="sparse":bucket["distance"]=ans
        self.n_calls["native_pairs_computed"]+=len(d)
        return ans
