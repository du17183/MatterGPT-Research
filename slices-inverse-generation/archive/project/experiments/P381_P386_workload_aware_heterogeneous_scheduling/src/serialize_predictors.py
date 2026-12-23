"""Export fitted scalar/phase models without changing the frozen scheduling roster."""
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor

from common_s01 import PR,MAN,csvrows,dump
from cost_model import X,Y


def asfloat(x):
    return float(x) if x else np.nan


def fit_ridge(xx,yy,columns):
    z=xx[:,columns]
    mu=z.mean(axis=0)
    sd=np.maximum(z.std(axis=0),1)
    design=np.column_stack((np.ones(len(z)),(z-mu)/sd))
    penalty=np.eye(len(columns)+1)*.5
    penalty[0,0]=0
    coef=np.linalg.solve(design.T@design+penalty,design.T@np.log1p(yy))
    return dict(columns=columns,mean=mu.tolist(),scale=sd.tolist(),coef=coef.tolist())


def main():
    rows=csvrows(PR/"P381_Task_Manifest.csv")
    held=csvrows(PR/"P381_Cost_Prediction_Results.csv")
    x=np.array([[float(r[k]) for k in X] for r in rows])
    fit=np.array([r["split"]=="train" for r in rows])
    model={}
    for tag in Y:
        y=np.array([asfloat(r[tag]) for r in rows])
        known=fit & np.isfinite(y)
        out=dict(B0=float(y[known].mean()),n=int(known.sum()))
        for name,col in (("B1",[0]),("B2",[0,1]),("B3",list(range(len(X))))):
            out[name]=fit_ridge(x[known],y[known],col)
        g=GradientBoostingRegressor(n_estimators=50,max_depth=2,min_samples_leaf=4,learning_rate=.06,random_state=381)
        g.fit(x[known],np.log1p(y[known]))
        b4=g.predict(x)
        target={r["case"]:float(r["pred"]) for r in held if r["stage"]==tag and r["model"]=="B4"}
        assert np.max(np.abs(np.maximum(.001,np.expm1(b4))-np.array([target[r["case_id"]] for r in rows])))<1e-10
        trees=[]
        for node in g.estimators_.flatten():
            tree=node.tree_
            trees.append({k:getattr(tree,k).tolist() for k in ("children_left","children_right","feature","threshold","value")})
        out["B4"]=dict(initial=float(g.init_.constant_.ravel()[0]),learning_rate=g.learning_rate,nodes=trees)
        model[tag]=out
    rest=np.maximum(0,np.array([float(r["wall"])-sum(asfloat(r[t]) if r[t] else 0 for t in Y[1:]) for r in rows]))
    model["wall_residual"]=fit_ridge(x[fit],rest[fit],[0,1])
    notes=dict(transform="log1p + expm1, floor 0.001",observed_cpu_stages=Y,
        features=X,models=model,B5="separate target, solve, refine B2 plus unattributed remainder",
        B6="after actual phase feedback; correction factor sqrt(clip(observed/predicted,0.5,2))")
    dump(PR/"fitted_predictor_coefficients.json",notes)


if __name__=="__main__":
    main()
