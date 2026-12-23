from check import *
sys.path.insert(0,'ref')
from fingerprint import color
def census():
 fn=bind('account','execute','ipiiipip')
 known=set(json.load(open('config/prior_colors.json')))
 with open('raw/account.csv','w') as f:
  print('uid,layout,digest,fresh,visits,reverse,paid,classes,limit,full',file=f)
  for rec in panel():
   for label,x,z,gold in variants(rec):
    if label=='block':
     fp=color(x);fresh=int(fp not in known);known.add(fp)
    d=np.zeros(12,np.int64);y=np.zeros_like(gold)
    fn(4,ptr(x),len(x),500,20,ptr(y),1,ptr(d))
    assert np.array_equal(y,gold) and d[6]==(gold[:,:200:10]>0).sum()
    print(rec['uid'],label,fp,fresh,*map(int,d[[2,3,5,6,7,8]]),sep=',',file=f)
if __name__=='__main__':census()

