"""Arithmetic witness for the first reported mismatch; supporting measurements only."""
from bench import *
import math
row=next(csv.DictReader(open('raw/failures.csv')))
case=next(x for x in cases() if x[1]==row['id'])
x,opt,meta=get(case)
c=Context(opt['args'],opt);j=int(row['point']);i=int(row['coordinate'])
with np.load(case[4]/'native.npz') as data:
    z=data['x'][j]
    lo,hi=np.array(opt['bounds']).T
    st=steps(z,lo,hi,opt['epsilon'])
    pts=points(z,st,np.arange(c.d))
    gram,r=geometry(c,pts,'B')
    val=(gram-c.targ)[i];a=val**2;b=np.float_power(val,2.0)
    delta=float.fromhex(row['N'])-float.fromhex(row['ref'])
    assert delta!=0 and diff(a,b).any()
    print('reference f',row['ref'],'numpy f',row['N'],'delta f',delta,'g delta',delta/(st[i]-z[i]))
    with open('raw/square.csv','w') as file:
        for l in np.where(diff(a,b))[0]:
            p=val[l]
            record(file,meta|dict(point=j,coord=i,slot=l,residual=p.hex(),square=a[l].hex(),mul=(p*p).hex(),float_power=b[l].hex(),math_pow=math.pow(float(p),2.).hex(),diag=bool(c.diag[l]),df=delta,dg=delta/(st[i]-z[i])))

