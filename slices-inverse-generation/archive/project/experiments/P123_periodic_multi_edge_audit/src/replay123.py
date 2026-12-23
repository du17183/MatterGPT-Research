"""Native parser receipt, exact model-feature counterexample, and batched reverse checks."""
import importlib.util
from collections import Counter
import math

import networkx as nx
import numpy as np
from pymatgen.core import Structure

from edges123 import *
from slices import core
from slices.tobascco_net import Net

P6=DXL/"experiments/20261121_compute-1_sli2cry_p6"
sys.path.insert(0,str(P6/"src"))
from geometry import GeometryObjective
sys.path.insert(0,str(I01/"src"))
from model122 import pack, dataset
import torch


def from_rows(q):
    idx=np.c_[q.edge_indices,q.to_jimages]
    return [(int(i),int(j),(int(a),int(b),int(c))) for i,j,a,b,c in idx]

def calc(f,h,edges):
    n=np.array([t for _,_,t in edges],dtype=float).reshape(-1,3)
    ix=np.array([(a,b) for a,b,t in edges],dtype=int).reshape(-1,2)
    return (f[ix[:,1]]-f[ix[:,0]]+n)@h

def toy_row(s,f,h,e):
    return dict(symbols=s,F0=f.tolist(),H0=h.tolist(),Y=f.tolist(),HY=h.tolist(),edges=normalized(e))

def toy_tests(native):
    h=np.diag([4.,4.,4.]);hf=np.diag([5.,7.,6.])
    f=np.array([[0.,0.,0.],[0.,0.,.25],[.21,.36,.46]])
    tests=[
       ("single","Na Cl O 0 1 +oo"),
       ("two","Na Cl O 0 1 +oo 0 1 -oo"),
       ("multi","Na Cl O 0 1 +oo 0 1 -oo 0 1 o+o 0 1 oo+ 0 1 ooo"),
       ("self","Na Cl O 0 1 ooo 0 0 +oo 0 0 -oo 0 0 o+o 0 0 ooo 0 0 +oo 1 0 ooo"),
    ]
    out=[]
    for name,text in tests:
        sy,edges,hdr=parse_raw(text)
        e=effective(edges)
        native.from_SLICES(text,strategy=4,fix_duplicate_edge=False)
        assert from_rows(native)==edges
        native.from_SLICES(text,strategy=4,fix_duplicate_edge=True)
        assert from_rows(native)==native_unique(edges)
        vector=calc(f,h,e)
        rev=calc(f,h,[reverse(g) for g in e])
        assert np.array_equal(rev,-vector)
        st=Structure(h,sy,f)
        get=np.array([st.get_distance(i,j,jimage=t) for i,j,t in e])
        assert np.allclose(get,np.linalg.norm(vector,axis=1),atol=1e-12)
        b=batch([(sy,e)]);assert unbatch(b)==[e]
        graph=Graph.from_edges(sy,e)
        result=equivalent(graph,Graph.from_edges(sy,[reverse(g) for g in e]))
        assert result.verdict=="EQUAL"
        shift=np.array([[1,0,0],[0,1,0],[1,-1,0]])
        u=np.array([[1,1,0],[0,1,0],[0,0,1]])
        v=np.rint(np.linalg.inv(u)).astype(int)
        ff=f@v+shift
        ee=[(i,j,tuple(np.asarray(t)@v+shift[i]-shift[j])) for i,j,t in e]
        assert np.allclose(calc(ff,u@h,ee),vector,atol=1e-12)
        assert equivalent(graph,Graph.from_edges(sy,ee)).verdict=="EQUAL"
        out.append(dict(case=name,raw=text,stats=stats(sy,edges),raw_edges=edges,canonical=e,
                  endpoint_only=[[i,j] for i,j,t in e],coalesced=sorted(spect(e)),B4_attr=b[1].tolist(),
                  vectors=vector.tolist(),reflected_vectors=rev.tolist(),geometry_distances=get.tolist(),
                  equivalent_reverse=True,equivalent_switch_and_GL=True))
    sy=("Na","Cl","O")
    anchors=[(0,0,(1,0,0)),(1,1,(0,1,0)),(2,2,(0,0,1)),(0,2,ZERO)]
    A=anchors+[(0,1,(-1,0,0)),(0,1,(1,0,0))]
    B=anchors+[(0,1,(0,-1,0)),(0,1,(0,1,0))]
    a=pack(toy_row(sy,f,h,A));b=pack(toy_row(sy,f,h,B))
    read=("z","mask","f","cell","pair")
    identical={k:bool(np.array_equal(a[k],b[k])) for k in read}
    assert all(identical.values()) and spect(A)==spect(B) and normalized(A)!=normalized(B)
    proof=equivalent(Graph.from_edges(sy,A),Graph.from_edges(sy,B))
    assert proof.verdict=="DIFFERENT"
    vp=calc(f,hf,A[-2:]);vq=calc(f,hf,B[-2:])
    ya=np.linalg.norm(vp,axis=1);yb=np.linalg.norm(vq,axis=1)
    assert np.max(abs(ya-yb))>1
    out.append(dict(case="controlled_B3_collision",raw_edges_A=A,raw_edges_B=B,full_distinguishes=True,
         B1_equal=True,B2_equal=True,endpoint_counts_equal=True,actual_I01_inputs_equal=identical,
         exact_graph_result=proof.verdict,initial_H=h.tolist(),strained_H=hf.tolist(),F=f.tolist(),
         target_edge_vectors_initial_A=calc(f,h,A[-2:]).tolist(),target_edge_vectors_initial_B=calc(f,h,B[-2:]).tolist(),
         target_edge_vectors_strained_A=vp.tolist(),target_edge_vectors_strained_B=vq.tolist(),
         target_strained_lengths_A=ya.tolist(),target_strained_lengths_B=yb.tolist(),
         max_length_gap_A=float(np.max(abs(ya-yb))),
         I01_pair_01=a["pair"][0,1].tolist(),I01_inputs_bitwise_equal=True))
    return out


def tree_chart(native):
    rows,v=native.convert_graph()
    net=Net(rows,dim=3)
    directed=nx.MultiDiGraph()
    directed.add_nodes_from(net.vertices())
    directed.add_edges_from(net.all_edges())
    edges=list(directed.edges)
    lookup={k:(i,j) for i,j,k in edges}
    undirected=nx.MultiGraph()
    undirected.add_nodes_from(net.vertices())
    undirected.add_edges_from(net.all_edges())
    keys=[k for _,_,k in nx.minimum_spanning_edges(undirected,algorithm="kruskal",data=False)]
    tree=nx.Graph()
    tree.add_nodes_from(directed.nodes)
    for k in keys:
        i,j=lookup[k]
        tree.add_edge(i,j,key=k)
    paths=nx.shortest_path(tree,source="1")
    g=np.zeros((len(native.atom_symbols),3),dtype=int)
    for j,path in paths.items():
        for a,b in zip(path[:-1],path[1:],strict=True):
            e=tree[a][b]["key"]
            g[int(j)-1]+=v[int(e[1:])-1] if lookup[e]==(a,b) else -v[int(e[1:])-1]
    if len(paths)!=len(g):
        raise ValueError("native spanning chart disconnected")
    return g,keys

def gauge_check(native, rawmap):
    samples=jsonl_gzip(P6/"profiling/solver_inputs.jsonl.gz")
    out=[]
    for r in samples:
        mid=r["id"];k=r["input"]
        try:
            raw=rawmap[mid]
            native.from_SLICES(raw,strategy=4,fix_duplicate_edge=True)
            e=from_rows(native)
            t,_=tree_chart(native)
            obj=GeometryObjective(k["kwargs"]["args"])
            f=np.array([s["abc"] for s in k["stage2"]["sites"]])
            x=np.asarray(k["end"])
            _,z,H=obj.unpack(x)
            arcs=obj.c+obj.t@z
            w0=calc(f,np.eye(3),e)
            w1=calc(f-t,np.eye(3),e)
            out.append(dict(id=mid,status="OK",without_switch_max=float(abs(w0-arcs).max()),
         corrected_max=float(abs(w1-arcs).max()),shifted_sites=int(np.any(t!=0,axis=1).sum())))
        except (ValueError,TypeError,KeyError,ArithmeticError,IndexError,RuntimeError) as err:
            out.append(dict(id=mid,status="ERROR",reason=repr(err)))
    return out

def jsonl_gzip(p):
    import gzip
    with gzip.open(p,"rt") as f:return [json.loads(l) for l in f]

def main():
    import time
    start=time.perf_counter()
    os_p=Path(core.__file__).resolve()
    assert os_p==NATIVE/"slices/core.py"
    native=core.SLICES(relax_model="none")
    old=jsonl(ROOT/"data/i01_index.jsonl")
    pairs={r["id"]:r for r in jsonl(I01/"data/aligned.jsonl")}
    examples=jsonl(ROOT/"P123_Examples.jsonl")
    corpus=old+[r for r in examples if r["scope"]=="P120"]
    native_rows=[];accepted=[];gauges={}
    for r in corpus:
        sy,edges,_=parse_raw(r["raw"])
        native.from_SLICES(r["raw"],strategy=4,fix_duplicate_edge=False)
        assert tuple(native.atom_symbols)==sy and from_rows(native)==edges
        native.from_SLICES(r["raw"],strategy=4,fix_duplicate_edge=True)
        xr=from_rows(native)
        assert xr==native_unique(edges)
        xdat,vs=native.convert_graph()
        assert len(xdat)==len(xr)==len(vs)
        assert Net(xdat,dim=3).graph.number_of_edges()==len(xr)
        native_rows.append(dict(id=r["id"],scope=r["seen_source"],raw=len(edges),native_fixed=len(xr),net=len(vs)))
        if r["id"] in pairs:
            t,_=tree_chart(native)
            gauges[r["id"]]=t.tolist()
            accepted.append((sy,effective(edges)))
    assert len(accepted)==495
    b=batch(accepted)
    assert unbatch(b)==[e for sy,e in accepted]
    np.savez_compressed(ROOT/"data/B4_edges_cpu.npz",edge_index=b[0],edge_attr=b[1],
         ptr=b[2],reverse_index=b[3],id=np.array(list(gauges)))
    # CPU calls only the frozen feature loader. No model instance or parameters.
    torch.set_num_threads(1)
    ids=list(gauges)
    packs=dataset([pairs[i] for i in ids])
    assert packs["pair"].shape==(495,20,20,7)
    emit(ROOT/"data/native_parser_replay.csv",native_rows)
    p6=gauge_check(native,{r["id"]:r["raw"] for r in old})
    emit(ROOT/"data/P6_tree_gauge.csv",p6)
    save(ROOT/"data/native_tree_gauges.json",gauges)
    tests=toy_tests(native)
    save(ROOT/"P123_Toy_Graph_Results.json",tests)
    no=[r for r in p6 if r["status"]=="OK"]
    p6s=dict(n=len(p6),success=len(no),nontrivial_gauge=sum(r["shifted_sites"]>0 for r in no),
             without_switch_inconsistent=sum(r["without_switch_max"]>1e-8 for r in no),
             max_with_switch=max((r["corrected_max"] for r in no),default=None))
    report=dict(native_n=len(native_rows),all_raw_and_normalized_matched=True,
              batch_graphs=len(accepted),batch_edges=int(len(b[1])),batch_exact=True,
              feature_batch_shape=list(packs["pair"].shape),
              torch_geometric_available=importlib.util.find_spec("torch_geometric") is not None,
              dgl_available=importlib.util.find_spec("dgl") is not None,p6_chart_check=p6s,
              wall_s=time.perf_counter()-start,gpu_h=0)
    save(ROOT/"data/engineering.json",report);print(json.dumps(report),flush=True)
if __name__=="__main__":
    main()
