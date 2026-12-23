"""Freeze public Validation and fresh Calibration targets without opening P146 Final."""
import json
import numpy as np
from conditional import D,PMD
from data189 import read_rows,dump,stable,sha


def main():
    label=np.load(D/"labels.npz")
    ys=label["y"]
    loc,scale=label["loc"],label["scale"]
    rows=list(read_rows())
    all_a=np.load(PMD/"channels.npz")["atoms"]
    nels=all_a.max()+1
    counts=np.stack([np.bincount(q[q>0],minlength=nels) for q in all_a])
    f=counts/counts.sum(1,keepdims=True)
    tr=label["Train"]
    panels=json.loads((D/"panels.json").read_text())
    seen={q["composition"] for v in panels.values() for q in v}
    fair=[]
    for i in sorted(label["Validation"],key=lambda j:stable("p197 new public validation",rows[j]["id"])):
        r=rows[i]
        if r["composition"] in seen:
            continue
        seen.add(r["composition"])
        fair.append(dict(row=int(i),id=r["id"],composition=r["composition"],atoms=r["atoms"],
                         e=float(ys[i,0]),b=float(ys[i,1]),CIF_sha=r["CIF_sha"]))
        if len(fair)==16:
            break
    assert len(fair)==16
    def controls(target):
        """Use Train properties from nearest elemental-fraction neighbors for support tags."""
        i=target["row"]
        dist=np.abs(f[tr]-f[i]).sum(1)
        top=tr[np.lexsort((tr,dist))[:64]]
        y=np.array([target["e"],target["b"]])
        limits=np.quantile(ys[top],[.1,.9],axis=0)
        radius=np.linalg.norm((ys[top]-y)/scale,axis=1)
        opts=[("base",*y)]
        for j,name,shift in [(0,"E",.35),(1,"B",.50)]:
            anchor=y[j]
            # Prespecified shift along the better supported direction. Exact pair
            # assignment and signs become fixed before any model generation.
            sign=1 if limits[1,j]-anchor>=anchor-limits[0,j] else -1
            z=y.copy()
            z[j]+=sign*shift
            if j==1 and z[j]<0:
                z[j]=anchor+shift
            opts.append((name,*z))
        opts.append(("joint",opts[-2][1],opts[-1][2]))
        frozen=[]
        for name,e,b in opts:
            v=np.array([e,b])
            r=np.linalg.norm((ys[top]-v)/scale,axis=1)
            k=int((r<=.5).sum())
            inside=bool(((v>=limits[0])&(v<=limits[1])).all())
            support="interpolation" if inside and k>=8 else ("low_support" if k<8 else "extrapolation")
            frozen.append(dict(name=name,e=float(e),b=float(b),support=support,
                               train_neighbors_in_radius=k,nearest_formula_distance=float(dist.min())))
        return dict(target,properties=frozen,neighbor_values=limits.tolist(),base_neighbors_in_radius=int((radius<=.5).sum()))
    out=dict(fair=fair,selection=[controls(t) for t in panels["validation"]],
             independent=[controls(t) for t in panels["independent"]])
    dump(D/"generation_panels.json",out)
    dump(D/"generation_panels_receipt.json",dict(panels_sha=sha(D/"generation_panels.json"),
        source_sha=sha(D/"panels.json"),script_sha=sha(__import__("pathlib").Path(__file__)),
        support="64 train nearest L1 elemental-fraction rows. Radius 0.5 in standard deviations, at least 8, 10–90% local marginal envelope. Diagnostic, no claim of physical feasibility."))
if __name__=="__main__":
    main()
