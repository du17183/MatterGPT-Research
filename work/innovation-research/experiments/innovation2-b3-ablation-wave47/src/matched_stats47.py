from stats47 import *
rows=[r for f in sorted((RAW/'matched').glob('*.json')) for r in read(f)]
assert len(rows)==84*3*2*4
table('matched-times.csv',rows)
e=[];tot=[];met=[]
for p in ('native','hard'):
    h={(r['i'],r['rep'],r['arm']):r for r in rows if r['protocol']==p}
    armset=['BC','BN','TC','TN']
    for a in armset:
        g=[h[i,j,a] for i in range(84) for j in range(3)]
        assert all(len({h[i,j,a]['states'] for j in range(3)})==1 for i in range(84))
        tot.append(dict(protocol=p,arm=a,ref=sum(r['reference'] for r in g),vs_N=sum(r['vs_N'] for r in g),physical=sum(r['physical'] for r in g)//3,overshoot=sum(r['physical']>15000 for r in g)))
    for k in ('wall_s','core_s'):
        t={a:np.array([[h[i,j,a][k] for j in range(3)] for i in range(84)]) for a in armset}
        m={a:np.median(q,axis=1) for a,q in t.items()}
        for i in range(84):met.append(dict(protocol=p,field=k,i=i,id=cases[i]['id'],**{a:v[i] for a,v in m.items()}))
        for a,b in [('BN','BC'),('TN','TC'),('TC','BC'),('TN','BN'),('TN','BC')]:
            reps=1-t[b].sum(0)/t[a].sum(0)
            e.append(dict(protocol=p,base=a,test=b,field=k,**effect(m[a],m[b]),rep1=reps[0],rep2=reps[1],rep3=reps[2]))
table('matched-totals.csv',tot);table('matched-medians.csv',met);table('matched-effects.csv',e)
print('matched',len(rows))
