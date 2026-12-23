"""Nested wall-time attribution on the unchanged P96 call graph."""
from collections import defaultdict
from contextlib import contextmanager,ExitStack
from time import perf_counter
from functools import wraps
from common438 import put


class Clock:
    def __init__(self):self.stack=[];self.totals=defaultdict(lambda:[0.,0.,0])
    @contextmanager
    def span(self,name):
        child=[0.];self.stack.append(child);t=perf_counter()
        try:yield
        finally:
            dt=perf_counter()-t;self.stack.pop()
            if self.stack:self.stack[-1][0]+=dt
            row=self.totals[name];row[0]+=dt;row[1]+=max(0.,dt-child[0]);row[2]+=1
    def apply(self,name,fn,*a,**k):
        with self.span(name):return fn(*a,**k)
    def rows(self):return {k:dict(inclusive_s=v[0],exclusive_s=v[1],calls=v[2]) for k,v in self.totals.items()}


@contextmanager
def hook(obj,name,label,clock):
    previous=getattr(obj,name)
    @wraps(previous)
    def call(*a,**k):return clock.apply(label,previous,*a,**k)
    setattr(obj,name,call)
    try:yield
    finally:setattr(obj,name,previous)


def profile(e,job,dest):
    import reconstruction_backend as r
    from slices import core
    from slices.tobascco_net import Net
    from pymatgen.core import Structure
    dec=e.geometry.original.DECODER; native=e.geometry.original
    time=Clock()
    mapping=[(r,'validated_edges','input_parse'),(r,'solve','periodic_exact_graph'),
        (dec,'from_SLICES','SLICES_parse'),(dec,'check_SLICES','native_graph_check'),
        (dec,'to_structures','SLICES_conversion_other'),(dec,'convert_graph','periodic_conversion'),
        (core,'run_gfnff_helper','GFN_FF_helper_init_execution'),(dec,'get_inner_p_target','GFN_FF_target_assembly'),
        (dec,'get_rescaled_lattice_vectors','stage1_lattice_scaling'),(dec,'initialize_x_bounds','stage1_bounds'),
        (Net,'simple_cycle_basis','periodic_conversion'),(Net,'get_cocycle_basis','periodic_conversion'),
        (Net,'get_metric_tensor','stage1_graph_metric'),(core,'fmin_l_bfgs_b','stage2_solver'),
        (dec,'relax','nequip_refinement'),(dec,'relax_large_cell1','nequip_refinement'),(dec,'relax_large_cell2','nequip_refinement'),
        (Structure,'to','CIF_write'),(native,'neighbor_list','terminal_neighbor_validation')]
    with ExitStack() as stack:
        for obj,name,label in mapping:stack.enter_context(hook(obj,name,label,time))
        with time.span('P96_other'):
            result=e.reconstruct(job['raw'],seed=job['seed'],index=0,folder=dest,required_eos=job['eligible'])
    put(dest/'outer_profile.json',time.rows())
    return result
