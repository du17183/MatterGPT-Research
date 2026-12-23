"""Sparse ordering, inverse-norm and iterative-solver probes on real P96 linearizations."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import reverse_cuthill_mckee
from scipy.sparse.linalg import LinearOperator, lsmr, onenormest, splu


def table(path,rows):
    with path.open("w") as f:
        fields=list(dict.fromkeys(k for row in rows for k in row))
        writer=csv.DictWriter(f,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def normal(j, damping):
    return sparse.csc_matrix(j.T@j)+damping*sparse.eye(j.shape[1],format="csc")


def main():
    p=ArgumentParser()
    p.add_argument("snapshots",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True)
    sparse_stats=[]
    optimization=[]
    condition=[]
    rank_updates=[]
    for path in sorted(a.snapshots.glob("d*/linearization_0.npz")):
        z=np.load(path,allow_pickle=False)
        case=path.parent.name
        j=z["jacobian"]
        res=z["residual"]
        if not np.isfinite(j).all() or not np.isfinite(res).all():
            raise ValueError(case)
        n=j.shape[1]
        span=max(float(np.abs(j).max()),1.)
        baseline_damp=span**2*1e-8
        h=normal(j,baseline_damp)
        b=-(j.T@res)
        solution=np.linalg.solve(h.toarray(),b)
        t=perf_counter()
        perm=reverse_cuthill_mckee(h,symmetric_mode=True)
        order_s=perf_counter()-t
        changed=[]
        for method in ("NATURAL","RCM","MMD_AT_PLUS_A","COLAMD"):
            mat=h[perm][:,perm] if method=="RCM" else h
            rhs=b[perm] if method=="RCM" else b
            tick=perf_counter()
            lu=splu(mat,permc_spec="NATURAL" if method=="RCM" else method)
            fact=perf_counter()-tick
            x=lu.solve(rhs)
            if method=="RCM":
                x=x[np.argsort(perm)]
            rel=float(np.linalg.norm(h@x-b)/max(np.linalg.norm(b),1e-30))
            sparse_stats.append(dict(case=case,method=method,n=n,residual_rows=j.shape[0],matrix_nnz=h.nnz,
                bandwidth=int(np.max(abs(mat.tocoo().row-mat.tocoo().col))),factor_nnz=lu.L.nnz+lu.U.nnz,
                factor_s=fact,rcm_symbolic_order_s=order_s if method=="RCM" else None,
                relative_linear_residual=rel,relative_solution_diff=float(np.linalg.norm(x-solution)/max(np.linalg.norm(solution),1e-30))))
        for sample,damping in enumerate((baseline_damp/10,baseline_damp*10,baseline_damp*100)):
            ha=normal(j,damping)
            s=perf_counter()
            x=reverse_cuthill_mckee(ha,symmetric_mode=True)
            recalc=perf_counter()-s
            changed.append(bool(np.any(x!=perm)))
            sparse_stats.append(dict(case=case,method="RCM_PATTERN_REUSE",n=n,residual_rows=j.shape[0],
                matrix_nnz=ha.nnz,regularization_id=sample,perm_same=not changed[-1],reorder_s=recalc,
                pattern_same=np.array_equal(h.indptr,ha.indptr) and np.array_equal(h.indices,ha.indices)))
        h_lu=splu(h)
        inv=LinearOperator(h.shape,h_lu.solve,rmatvec=lambda x:h_lu.solve(x,trans="T"))
        est=float(onenormest(h)*onenormest(inv))
        ref_cond=float(np.linalg.cond(h.toarray(),p=1))
        condition.append(dict(case=case,estimate=est,explicit=ref_cond,estimate_over_reference=est/ref_cond))
        new=np.zeros(n)
        new[int(np.argmax(np.diag(h.toarray())))]=span*1e-2
        h2=h+sparse.csc_matrix(np.outer(new,new))
        y=h_lu.solve(new)
        delta=h_lu.solve(b)-y*((new@h_lu.solve(b))/(1+new@y))
        check=splu(h2.tocsc()).solve(b)
        rank_updates.append(dict(case=case,scenario="controlled one-column damping update",n=n,
                                residual_rel=float(np.linalg.norm(h2@delta-b)/max(np.linalg.norm(b),1e-30)),
                                relative_diff=float(np.linalg.norm(delta-check)/max(np.linalg.norm(check),1e-30))))
        for variant in ("dense-qr","lsmr","lsmr-jacobi","lsmr-linearoperator"):
            aug=sparse.vstack((sparse.csr_matrix(j),sparse.eye(n,format="csr")*np.sqrt(baseline_damp)),format="csr")
            target=np.r_[-res,np.zeros(n)]
            steps=None
            t=perf_counter()
            if variant=="dense-qr":
                v=np.linalg.lstsq(aug.toarray(),target,rcond=None)[0]
            else:
                scale=np.sqrt(np.maximum(np.asarray(aug.multiply(aug).sum(axis=0)).ravel(),1e-30))
                if variant=="lsmr-jacobi":
                    mat=aug@sparse.diags(1/scale)
                elif variant=="lsmr-linearoperator":
                    scale=np.ones(n)
                    def mv(x):
                        return np.r_[j@x,np.sqrt(baseline_damp)*x]
                    def rm(x):
                        return j.T@x[:j.shape[0]]+np.sqrt(baseline_damp)*x[j.shape[0]:]
                    mat=LinearOperator(aug.shape,matvec=mv,rmatvec=rm)
                else:
                    scale=np.ones(n)
                    mat=aug
                result=lsmr(mat,target,atol=1e-10,btol=1e-10,maxiter=12*n)
                v=result[0]/scale
                steps=int(result[2])
            optimization.append(dict(case=case,method=variant,steps=steps,wall_s=perf_counter()-t,
                augmented_residual=float(np.linalg.norm(aug@v-target)),norm_gradient=float(np.linalg.norm(aug.T@(aug@v-target)))))
    table(a.out/"065-067_sparse_order.csv",sparse_stats)
    table(a.out/"068-074_lsmr.csv",optimization)
    table(a.out/"069_condition.csv",condition)
    table(a.out/"071_rank_one.csv",rank_updates)
    (a.out/"scope.json").write_text(json.dumps(dict(source="recorded P96 Stage 2 Jacobians and residuals",
        cases=sorted({r["case"] for r in condition}),scope="linearized algebra; complete nonlinear P96 not rerun",
        synthetic_perturbation="regularization only or rank-one damping; never counted as generated CIF",
        rcm_cache="verified order reuse across diagonal value changes; no symbolic factorization reuse claim"),indent=2)+"\n")


if __name__=="__main__":
    main()
