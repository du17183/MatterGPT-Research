from bench import *
assert os.sched_getaffinity(0)=={4}
methods=names|{'KeyJoin':(load('key'),4)}
def mat(u):
 b=np.fromfile('data/abi/'+u+'.bin',np.int32);n,w,h=b[:3]
 assert n<=2047 and w==42
 rows=b[3+n:3+n+n*w].reshape(n,w);t=np.zeros((n,66),np.int32)
 t[:,:40]=rows[:,:40];t[:,64:]=rows[:,-2:]
 assert (rows[:,-1]<=40).all()
 y=b[3+n+n*w:].reshape(n,221);assert (y[:,0]==np.arange(1,n+1)).all()
 return t,y[:,1:]
def panel():
 for item in json.load(open('config/admission.json')):
  if item['status']!='kept':continue
  uid=item['id'];x,orig=mat(uid)
  assert orig.shape==(len(x),220)
  assert hashlib.sha256(orig.tobytes()).hexdigest()==item['native']
  assert np.array_equal(reference(x,[(500,20)])[500,20],orig)
  yield uid,x
if __name__=='__main__':bench(panel(),'confirm',methods,cases,9,931762,520000)

