from confirm import *
methods2={k:methods[k] for k in ['Join','Reverse','Lazy','KeyJoin','Lift']}
methods2.update(LocalKey=(load('local'),0),LiftKey=(load('liftkey'),0),LocalJoin=(load('localjoin'),0))
os.chdir('replication')
bench(panel(),'independent',methods2,[(500,20)],9,758963,760000)

