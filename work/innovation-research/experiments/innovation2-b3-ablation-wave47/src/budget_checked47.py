"""Preserve the sealed code. A denial during eager initialization has no ScalarFunction and zero nfev."""
import inspect
from budget47 import *
def checked():
    src=inspect.getsource(generic)
    old='nfev=inner[0].nfev,fg=len(order)'
    assert src.count(old)==1
    scope=dict(generic.__globals__)
    exec(compile(src.replace(old,'nfev=(inner[0].nfev if inner else 0),fg=len(order)'),'<W47-generic-denial-receipt>','exec'),scope)
    return scope['generic']
if __name__=='__main__':
    lane=sys.argv[1];mode=sys.argv[2];out=RAW/('cost-'+lane)
    assert mode in ('all','edges')
    ids=sorted(set(x['i'] for x in read(CFG/'plan.json')[lane]))
    pool=Ordered(3);dec=core.SLICES(relax_model='none');cache=Shared()
    try:
        if mode=='all':
            out.mkdir()
            controlled(lane,dec,cache,out,ids)
        assert len(list(out.glob('time_*.json')))==126 and not list(out.glob('boundary_*.json'))
        edge_dir=RAW/('edges-'+lane);edge_dir.mkdir()
        fn=checked()
        bind(edge_compare,generic=fn,map_exact=bind(fn,D01=MapExact))(dec,cache,edge_dir,sorted(ids),pool)
    finally:pool.close()
