from train146 import *
from model141 import event_ids
a,t,v,m=load_inputs()
b=small_sets(t)
print(len(a),len(t),len(v),m)
for size,rr in b.items():
    for r in rr:event_ids(sequence(r["seq"]))
    print(size,len(set(r["composition"] for r in rr)))
z=rank_data(a)
print({k:sum(x["split"]==k for x in z) for k in ("Train","Validation","Calibration")})
model=native_dual(INIT)
for i,r in enumerate(b[32]):r["shuffled"]=b[32][(i+5)%32]["prop"]
print(assessment(model,b[32][:4],"cpu","B",m))
print(phase_gradients(model,b[32][:4],"cpu",32,0))
