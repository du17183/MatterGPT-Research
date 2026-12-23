"""Compare exact tree charts, cycle voltages, and Cartesian vectors."""
import itertools
from collections import Counter
import networkx as nx
from sympy import Matrix
from sympy.matrices.normalforms import hermite_normal_form, smith_normal_form
from sympy.polys.domains import ZZ
from pymatgen.core import Structure
from common124 import *

U_LIST=[
 np.array([[1,1,0],[0,1,1],[0,0,1]],int),
 np.array([[0,1,0],[1,0,0],[0,0,1]],int),
 np.array([[1,0,0],[2,1,0],[-1,1,1]],int)]
TOL=1e-8

def tree_build(e,n,indices):
    route=nx.Graph()
    route.add_nodes_from(range(n))
    for q in indices:
        i,j=e[q]
        if i!=j and not nx.has_path(route,int(i),int(j)):
            route.add_edge(int(i),int(j),eid=int(q))
    return route

def tree_raw_saved(args):
    return [int(row[2][1:])-1 for row in args[9]]

def signed_path(tree,e,i,j):
    steps=nx.shortest_path(tree,source=int(i),target=int(j))
    allowed=[]
    for a,b in zip(steps[:-1],steps[1:],strict=True):
        eid=tree[a][b]["eid"]
        allowed.append((eid,1 if tuple(e[eid])==(a,b) else -1))
    return allowed

def tree_potential(tree,e,t):
    k=np.zeros((tree.number_of_nodes(),3),dtype=int)
    for comp in nx.connected_components(tree):
        first=min(comp)
        for i in sorted(comp):
            for row,d in signed_path(tree,e,first,i):k[i]+=d*t[row]
    return k

def cycles(tree,e):
    outputs=[]
    fixed={v["eid"] for i,j,v in tree.edges(data=True)}
    for row,(i,j) in enumerate(e):
        if row in fixed:continue
        rest=signed_path(tree,e,j,i)
        c=np.zeros(len(e),int)
        c[row]=1
        for r,v in rest:c[r]+=v
        outputs.append(c)
    return np.array(outputs).reshape(-1,len(e))

def hnf(w):
    if len(w)==0:return []
    m=hermite_normal_form(Matrix(w.T.tolist()))
    return [[int(a) for a in x] for x in m.tolist()]

def wind_info(e,t,n):
    tree=tree_build(e,n,range(len(e)))
    c=cycles(tree,e)
    hv=hnf(c@t)
    rank=len(hv[0]) if hv else 0
    smith=smith_normal_form(Matrix(hv),domain=ZZ) if rank else Matrix(0,0,[])
    invariants=[abs(int(smith[j,j])) for j in range(rank)]
    return c,hv,rank,invariants

def ecode(e,t):
    return [(int(a),int(b),list(map(int,g))) for (a,b),g in zip(e,t,strict=True)]

def main():
    start=time.perf_counter()
    raw={r["id"]:r for r in journal(AMFR/"cohort.jsonl")}
    contexts=journal(INPUT)
    assert len(contexts)==48
    gtab=[];ctab=[];utab=[];pack=[]
    rng=np.random.default_rng(12401)
    def cart(test,reference):
        return float(np.max(np.abs(test-reference),initial=0.))
    for item in contexts:
        rid=item["id"];inp=item["input"];args=inp["kwargs"]["args"]
        s=Structure.from_dict(inp["stage2"])
        h=s.lattice.matrix; f_tree=s.frac_coords
        ty,tr,_=parse_raw(raw[rid]["SLICES"])
        edges=native_unique(tr); e,t=split_edges(edges); m=len(ty)
        assert tuple(x.specie.symbol for x in s)==ty
        obj=GeometryObjective(args)
        _,z,g=obj.unpack(np.asarray(inp["end"]))
        reference=(obj.c+obj.t@z)@h
        assert np.allclose(h@h.T,g,rtol=1e-10,atol=1e-10)
        from_native=tree_raw_saved(args)
        native_tree=tree_build(e,m,from_native)
        a=tree_potential(native_tree,e,t)
        f=f_tree-a
        ef,et=sw(f,e,t,a)
        z0=geom(f,e,t)
        ref=z0@h
        assert np.allclose(np.array([s.get_distance(int(i),int(j),jimage=tuple(n-a[j]+a[i])) for (i,j),n in zip(e,t,strict=True)]),
             np.linalg.norm(ref,axis=1),atol=TOL,rtol=0)
        c0=cycles(native_tree,e); winding=c0@t
        assert hnf(winding)==hnf(c0@et)
        incidence=np.zeros((m,len(e)),int)
        for b,(i,j) in enumerate(e):incidence[i,b]-=1;incidence[j,b]+=1
        assert np.all(incidence@c0.T==0)
        native_error=cart(geom(ef,e,et)@h,reference)
        case=dict(id=rid,H=h.tolist(),F_stage2_tree=f_tree.tolist(),F_raw_chart=f.tolist(),
              raw=raw[rid]["SLICES"],raw_edges=tr,edge_ids=[f"e{j+1}" for j in range(len(e))],native_rows=ecode(e,t),
              native_tree_rows=ecode(e,et),reference_native_cart=reference.tolist(),cartesian_raw=ref.tolist(),
              native_tree_ids=from_native,native_k=a.tolist(),native_cycle_basis=c0.tolist(),native_winding=winding.tolist(),
              transforms={},cycle_lattice_HNF=hnf(winding))
        for name,diff in (("raw_coherent",cart(ref,reference)),("tree_coherent",native_error),
                          ("raw_T_on_native_tree_F",cart(geom(f_tree,e,t)@h,reference)),
                          ("reverse_edges",cart(geom(f,e[:,::-1],-t)@h,-reference)),
                          ("periodic_self",cart(ref[e[:,0]==e[:,1]],reference[e[:,0]==e[:,1]]))):
            gtab.append(dict(id=rid,case=name,cartesian_max_A=diff,
                 role="negative_control" if name=="raw_T_on_native_tree_F" else "identity",
                 passed=diff>TOL if name=="raw_T_on_native_tree_F" else diff<=TOL,
                 n_edges=int(np.sum(e[:,0]==e[:,1])) if name=="periodic_self" else len(edges)))
        x=np.zeros((m,3),int)
        x[(m-1)//2]=[1,-2,3]
        choices={"single_node":x,"independent_nodes":rng.integers(-3,4,(m,3)),
                 "wrap":-np.floor(f).astype(int)}
        for name,k in choices.items():
            f1,t1=sw(f,e,t,k)
            err=cart(geom(f1,e,t1)@h,reference)
            gtab.append(dict(id=rid,case=name,cartesian_max_A=err,role="identity",passed=err<=TOL,n_edges=len(edges)))
            assert np.array_equal(c0@t1,winding)
            ctab.append(dict(id=rid,case=name,cycles=len(c0),cycle_winding_exact=True,lattice_equal=True,
                              incidence_closed=True,wind_rank=(len(hnf(winding)[0]) if hnf(winding) else 0),passed=True))
            case["transforms"][name]=k.tolist()
        centered=f+np.array([.35,-.17,.42])
        err=cart(geom(centered,e,t)@h,reference)
        gtab.append(dict(id=rid,case="global_origin",cartesian_max_A=err,role="identity",passed=err<=TOL,n_edges=len(edges)))
        for key,perm in (("reverse_tree_order",range(len(e)-1,-1,-1)),("seeded_alternative_tree",rng.permutation(len(e)))):
            new=tree_build(e,m,perm);k=tree_potential(new,e,t)
            f1,t1=sw(f,e,t,k)
            err=cart(geom(f1,e,t1)@h,reference)
            gtab.append(dict(id=rid,case=key,cartesian_max_A=err,role="identity",passed=err<=TOL,n_edges=len(edges)))
            c1=cycles(new,e)
            direct=np.array_equal(c1@t1,c1@t)
            lattice=hnf(c1@t1)==hnf(winding)
            closed=not bool(np.any(incidence@c1.T))
            ctab.append(dict(id=rid,case=key,cycles=len(c1),cycle_winding_exact=direct,
                 lattice_equal=lattice,incidence_closed=closed,wind_rank=len(hnf(winding)[0]),passed=direct and lattice and closed))
            case["transforms"][key]=dict(tree_ids=[int(d["eid"]) for _,_,d in new.edges(data=True)],
                     k=k.tolist(),basis=c1.tolist(),winding=(c1@t1).tolist())
        for j,u in enumerate(U_LIST):
            inv=np.rint(np.linalg.inv(u)).astype(int)
            assert np.array_equal(inv@u,np.eye(3,dtype=int))
            f2,h2,t2=f@inv,u@h,t@inv
            k=-np.floor(f2).astype(int)
            f2,t2=sw(f2,e,t2,k)
            d=cart(geom(f2,e,t2)@h2,reference)
            gd=cart(spd(h2),u@spd(h)@u.T)
            wd=bool(np.array_equal(c0@t2,winding@inv))
            utab.append(dict(id=rid,transform=j,det=int(round(np.linalg.det(u))),cartesian_max_A=d,
                  metric_covariant_max_A2=gd,cycle_windings_equivariant=wd,passed=d<=TOL and gd<=TOL and wd))
            case["transforms"][f"basis_{j}"]=dict(U=u.tolist(),k=k.tolist(),t=t2.tolist())
        pack.append(case)
    emit(ROOT/"P124_Gauge_Transform_Tests.csv",gtab)
    emit(ROOT/"P124_Cycle_Invariant_Tests.csv",ctab)
    emit(ROOT/"P124_Lattice_Basis_Tests.csv",utab)
    with gzip.open(ROOT/"data/gauge_records.jsonl.gz","wt") as s:
        for p in pack:s.write(json.dumps(p,separators=(",",":"))+"\n")
    ok=all(x["passed"] for x in gtab+ctab+utab)
    pos=[x["cartesian_max_A"] for x in gtab if x["role"]=="identity"]
    neg=[x["cartesian_max_A"] for x in gtab if x["role"]=="negative_control"]
    save(ROOT/"data/A_receipt.json",dict(pass_gate=ok,graphs=len(pack),identity_rows=len(pos),neg_bad=sum(v>TOL for v in neg),
          cycles=len(ctab),basis=len(utab),max_identity=max(pos),max_basis=max(v["cartesian_max_A"] for v in utab),
          max_covariant_metric=max(v["metric_covariant_max_A2"] for v in utab),
          p6_sha=sha_file(INPUT),gpu_h=0,wall_s=time.perf_counter()-start))
    print("P124 phase A",ok,max(pos),max(v["cartesian_max_A"] for v in utab),flush=True)
    raise SystemExit(0 if ok else 1)
if __name__=="__main__":main()
