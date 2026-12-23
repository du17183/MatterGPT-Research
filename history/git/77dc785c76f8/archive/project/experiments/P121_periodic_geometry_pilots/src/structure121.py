"""Real crystal invariance, topology features, cycles, and transfer pilots."""
from itertools import combinations
import warnings

from scipy.linalg import eigvalsh
from pymatgen.analysis.local_env import EconNN
from pymatgen.core import Structure

from common121 import *
from geometry_data120 import make_matcher, pair


def arrays(r):
    return np.array(r["F"]), np.array(r["H"])


def raw_features(g):
    t = np.array([t for _,_,t in g.edges], dtype=float).reshape(-1,3)
    if not len(t):
        return np.r_[feat(g), np.zeros(8)]
    return np.r_[feat(g), np.abs(t).mean(0), t.std(0), np.linalg.norm(t, axis=1).mean(), np.linalg.norm(t, axis=1).max()]


def rank_fit(x, y, xv=None):
    mu = x.mean(0)
    scale = x.std(0)
    scale[scale < 1e-9] = 1.
    z = (x - mu) / scale
    view_delta = np.zeros((x.shape[1], x.shape[1]))
    if xv is not None:
        delta = (xv-x)/scale
        view_delta = delta.T@delta
    reg = 2*np.eye(x.shape[1])
    w = np.linalg.solve(z.T@z + reg + view_delta, z.T@(y-y.mean()))
    return lambda q: (q-mu)/scale@w + y.mean()


@timer
def E():
    rows = aligned()
    rng = np.random.default_rng(12105)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        x = np.array([raw_features(graph(r)) for r in rows])
        views = np.array([raw_features(view(*arrays(r),graph(r),rng)[2]) for r in rows])
    actual = np.array([abs(np.linalg.det(r["H"]))/len(r["symbols"]) for r in rows])
    y = np.log(actual)
    train = np.array([r["fold"]=="train" for r in rows])
    test = np.array([r["fold"]=="test" for r in rows])
    prediction={}
    for name,n,use in (("composition",8,False),("graph_invariants",17,False),("raw_graph",25,False),("paired_consistency",25,True)):
        model=rank_fit(x[train,:n],y[train],views[train,:n] if use else None)
        prediction[name]=model(x[test,:n]),model(views[test,:n])
    output=[]
    for j,i in enumerate(np.flatnonzero(test)):
        row=dict(id=rows[i]["id"],volume_atom=actual[i])
        for key,(point,augmented) in prediction.items():
            row.update({f"{key}_pred":float(np.exp(point[j])),f"{key}_view_log_difference":float(abs(augmented[j]-point[j]))})
        output.append(row)
    emit(H/"data/E_volume.csv",output)
    ma={k:{"volume_mae":float(np.mean(np.abs(np.exp(p)-actual[test]))),"log_mae":float(np.mean(np.abs(p-y[test]))),
           "view_delta_log":float(np.mean(abs(v-p)))} for k,(p,v) in prediction.items()}
    gain=1-ma["paired_consistency"]["volume_mae"]/ma["composition"]["volume_mae"]
    delta=abs(np.exp(prediction["paired_consistency"][0])-actual[test])-abs(np.exp(prediction["graph_invariants"][0])-actual[test])
    return dict(status="CONDITIONAL GO" if gain>=.05 and interval(delta)[1]<0 else "STOP",
        train=int(train.sum()),test=int(test.sum()),metrics=ma,improvement_vs_composition=gain,
        paired_consistency_minus_handcrafted_CI=interval(delta),scope="log-volume proxy only")


def edge_length_set(f,h,g):
    return np.sort([np.linalg.norm((f[j]-f[i]+np.asarray(t))@h) for i,j,t in g.edges])


@timer
def F():
    rows=sorted((r for r in aligned() if r["fold"]=="test"),key=lambda r:digest("F121|"+r["id"]))[:192]
    out=[]
    rng=np.random.default_rng(12106)
    for r in rows:
        f,h=arrays(r);g=graph(r)
        f2,h2,g2,per,k,U,a=view(f,h,g,rng)
        inv=np.argsort(per)
        restored=(f2[inv]+k)@U-a
        Q=np.linalg.inv(U)
        metric=h@h.T
        metric2=h2@h2.T
        perturb=np.diag([1.05,.96,1.02])@EMAIL_REDACTED([1.05,.96,1.02])
        ra=np.linalg.norm(np.log(eigvalsh(perturb,metric)))
        rb=np.linalg.norm(np.log(eigvalsh(U@perturb@U.T,metric2)))
        eq=equivalent(g,g2)
        out.append(dict(id=r["id"],status=eq.verdict,graph_map_candidates=eq.node_maps,
            raw_site_mae=float(np.mean(abs(wrap(f2-f)))),permutation_site_mae=float(np.mean(abs(wrap(f2[inv]-f)))),
            edge_max=float(np.max(abs(edge_length_set(f,h,g)-edge_length_set(f2,h2,g2)),initial=0)),
            site_max=float(np.max(abs(wrap(restored-f)))),cell_max=float(np.max(abs(Q@metric2@Q.T-metric))),
            pbc_error=abs(pbc_distance(f,h)-pbc_distance(f2,h2)),aifm_error=float(abs(ra-rb))))
    emit(H/"data/F_orbit.csv",out)
    q={name:max(r[name] for r in out) for name in ("edge_max","site_max","cell_max","pbc_error","aifm_error")}
    count=Counter(r["status"] for r in out)
    return dict(status="PASS_MATHEMATICS" if max(q.values())<1e-8 and count["EQUAL"]==len(out) else "STOP",n=len(out),
        exact_graph_status=dict(count),max_errors=q,raw_site_mean=float(np.mean([r["raw_site_mae"] for r in out])),
        permutation_only_mae=float(np.mean([r["permutation_site_mae"] for r in out])),known_witness=True,
        scope="no unknown structure-alignment or PLU inference test")


def extract(s):
    nn=EconNN(tol=.2,cutoff=10.,cation_anion=False,use_fictive_radius=False)
    ee=[]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for i,near in enumerate(nn.get_all_nn_info(s)):
            for q in near:
                ee.append((i,int(q["site_index"]),tuple(map(int,q["image"]))))
    return Graph.from_edges([x.specie.symbol for x in s],ee)


@timer
def G():
    pool=[r for r in aligned() if r["fold"]=="test"]
    refs=sorted(pool,key=lambda r:digest("G121|"+r["id"]))[:64]
    st=jsonlines(AMFR/"profiling/full_stage12.jsonl")
    S={r["id"]:r for r in jsonlines(AMFR/"profiling/cohort.jsonl")}
    out=[]
    for r in refs:
        f,h=arrays(r);g=graph(r);distances=edge_length_set(f,h,g)
        # derivative of the positive-only smooth edge consistency score along log isotropic scale
        d=np.clip((distances-3.)/.25,-50,50)
        step=-.08*float(np.mean(distances/.25/(1+np.exp(-d))))
        scale=float(np.exp(step))
        m=pbc_distance(f,h)
        for mode,c in (("reference",1.),("soft_step",scale),("stress_shrink",.4)):
            x=Structure(h*c,g.symbols,f)
            try:
                e=equivalent(g,extract(x)).verdict
                out.append(dict(id=r["id"],mode=mode,e2=e,minimum_A=m*c,volume_A3=x.volume,
                     soft_loss=float(np.logaddexp(0,(distances*c-3.)/.25).mean())))
            except (ValueError,RuntimeError,IndexError,ZeroDivisionError) as error:
                out.append(dict(id=r["id"],mode=mode,e2="REENCODE_FAILURE",error=repr(error)))
    # Native archived Stage 2 endpoints use the same independent hard re-encoder.
    native=sorted(st,key=lambda r:digest("Gnative|"+r["id"]))[:64]
    for r in native:
        try:
            q=r.get("stage2_structure") or r.get("stage2") or r.get("structure_stage2")
            if not q:
                raise ValueError("missing Stage 2 endpoint")
            if isinstance(q,dict) and "lattice" not in q:
                q=q.get("structure") or q.get("cif") or q
            x=Structure.from_dict(q) if isinstance(q,dict) else Structure.from_str(q,fmt="cif")
            e=equivalent(parse(S[r["id"]]["SLICES"]),extract(x)).verdict
            out.append(dict(id=r["id"],mode="native_Stage2",e2=e,minimum_A=pbc_distance(x.frac_coords,x.lattice.matrix),volume_A3=x.volume))
        except (ValueError,RuntimeError,TypeError,KeyError,AttributeError,IndexError,ZeroDivisionError) as error:
            out.append(dict(id=r["id"],mode="native_Stage2",e2="REENCODE_FAILURE",error=repr(error)))
    emit(H/"data/G_cycles.csv",out)
    summary={k:dict(Counter(r["e2"] for r in out if r["mode"]==k)) for k in ("reference","soft_step","stress_shrink","native_Stage2")}
    first={r["id"]:r for r in out if r["mode"]=="reference" and "minimum_A" in r}
    step={r["id"]:r for r in out if r["mode"]=="soft_step" and "minimum_A" in r}
    loss_improves_and_distance_shortens=sum(step[k]["soft_loss"]<first[k]["soft_loss"] and step[k]["minimum_A"]<first[k]["minimum_A"] for k in first.keys()&step.keys())
    return dict(status="STOP_AS_SOLE_LOSS",by_mode=summary,soft_improvement_with_shorter_contacts=loss_improves_and_distance_shortens,
        independent_distance="angstrom, closest periodic distinct images",scope="one-coordinate relaxation counterexample, no generated endpoints")


def transfer(f,h,ga,gb,proof):
    """Transport a donor along an exact unlabeled graph witness using row coordinates."""
    p=np.array(proof.node_map,dtype=int)
    if proof.basis_a and len(proof.basis_a)!=3:
        raise ValueError("rank-deficient donor needs a completed integer basis witness")
    U=np.eye(3,dtype=int) if not proof.basis_a else np.rint(np.linalg.solve(proof.basis_a,proof.basis_b)).astype(int)
    if abs(round(np.linalg.det(U)))!=1:
        raise ValueError("non-unimodular witness")
    # A direction u -> v sees t_B = t_A U + k_v - k_u.
    back=gb.relabel(tuple(p))
    adjacency=defaultdict(list)
    for (i,j),aa in ga.bundles.items():
        old=np.asarray(aa)@U
        new=np.asarray(back.bundles[(i,j)])
        if i==j:
            continue
        shift=new.mean(0)-old.mean(0)
        k=np.rint(shift).astype(int)
        if not np.allclose(k,shift) or sorted(map(tuple,old+k))!=sorted(map(tuple,new)):
            raise ValueError("edge potential mismatch")
        adjacency[i].append((j,k))
        adjacency[j].append((i,-k))
    gauges={}
    for i in range(len(f)):
        if i in gauges:continue
        gauges[i]=np.zeros(3,dtype=int)
        queue=[i]
        for j in queue:
            for v,k in adjacency[j]:
                w=gauges[j]+k
                if v in gauges:
                    if not np.array_equal(gauges[v],w):raise ValueError("cycle switching mismatch")
                else:
                    gauges[v]=w;queue.append(v)
    ordered=np.empty_like(f)
    for j,v in enumerate(p):ordered[v]=f[j]@U-gauges[j]
    new_H=np.linalg.inv(U)@h
    remapped=Graph.from_edges(gb.symbols,((int(p[i]),int(p[j]),(np.asarray(t)@U+gauges[j]-gauges[i]).tolist()) for i,j,t in ga.edges))
    if remapped.edges!=gb.edges:raise ValueError("final transplanted witness mismatch")
    return ordered,new_H


@timer
def I():
    pool=aligned()
    train=[r for r in pool if r["fold"]=="train"]
    test=[r for r in pool if r["fold"]=="test"]
    by_bucket=defaultdict(list);by_n=defaultdict(list);out=[]
    for r in train:
        g=Graph.from_edges(["X"]*len(r["F"]),r["edges"])
        by_bucket[g.bucket].append((r,g))
        by_n[len(r["F"])].append(r)
    rng=np.random.default_rng(12109)
    from pymatgen.core import Element
    def degrees(r):
        return np.sort([Element(x).Z for x in r["symbols"]])
    numeric={r["id"]:degrees(r) for r in pool}
    ma=make_matcher(False)
    for q in test:
        g=Graph.from_edges(["X"]*len(q["F"]),q["edges"])
        donors=by_n[len(q["F"])]
        record=dict(id=q["id"],shortlist=len(by_bucket[g.bucket]),status="NO_EXACT_DONOR")
        if not donors:
            out.append(record|dict(status="NO_SAME_N"));continue
        actual=Structure(q["H"],q["symbols"],q["F"])
        vol=lambda r:abs(np.linalg.det(r["H"]))/len(r["F"])
        random=donors[int(rng.integers(len(donors)))]
        near=min(donors,key=lambda r:(np.linalg.norm(numeric[q["id"]]-numeric[r["id"]]),r["id"]))
        record.update(random_abs_log_volume=float(abs(np.log(vol(random)/vol(q)))),
                      composition_abs_log_volume=float(abs(np.log(vol(near)/vol(q)))))
        for d,h in by_bucket[g.bucket]:
            assert d["composition"]!=q["composition"]
            proof=equivalent(h,g,candidate_cap=200,map_cap=200)
            if proof.verdict=="UNKNOWN":
                record.update(status="UNRESOLVED_DONOR")
            if proof.verdict!="EQUAL":continue
            try:
                f2,h2=transfer(*arrays(d),h,g,proof)
                transplanted=Structure(h2,q["symbols"],f2)
                is_match,asym=pair(actual,transplanted,ma)
                record.update(status="TRANSFERRED",donor=d["id"],matches=is_match,asym=asym,
                     abs_log_volume=float(abs(np.log(vol(d)/vol(q)))),minimum_A=pbc_distance(f2,h2))
                break
            except (ValueError,RuntimeError,KeyError,np.linalg.LinAlgError) as error:
                record.update(status="TRANSFER_FAILURE",error=repr(error))
        out.append(record)
    emit(H/"data/I_transfer.csv",out)
    good=[r for r in out if r["status"]=="TRANSFERRED"]
    avg=lambda name:float(np.mean([r[name] for r in good])) if good else None
    frac=len(good)/len(out)
    return dict(status="CONDITIONAL GO" if frac>=.1 and good and avg("abs_log_volume")<avg("composition_abs_log_volume") else "STOP",
         train=len(train),test=len(out),status_counts=dict(Counter(r["status"] for r in out)),coverage=frac,
         match=sum(r["matches"] for r in good),abs_log_volume={k:avg(k) for k in
          ("abs_log_volume","random_abs_log_volume","composition_abs_log_volume")},same_budget_native_rerun=False)
