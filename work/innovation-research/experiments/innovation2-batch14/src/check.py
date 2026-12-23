from flow14 import *
import itertools,ast
torch.set_num_threads(1)
def test_law(groups,yprob,noise):
 # Explicit joint states, no learned quantities. Conditional generator
 # marginalization checked against the derivative of the exact mixture.
 space=list(product([0,1],repeat=3));m=len(space)
 mat=np.asarray(space);src=np.prod(np.where(mat,noise,1-noise),axis=1)
 def pk(t):
  joint=np.zeros((m,m));der=np.zeros_like(joint)
  for i,x in enumerate(space):
   for j,y in enumerate(space):
    factors=[];grad=[]
    for I in groups:
     p=np.prod([noise if x[k] else 1-noise for k in I]);e=int(all(x[k]==y[k] for k in I))
     factors.append((1-t)*p+t*e);grad.append(e-p)
    joint[i,j]=yprob[j]*math.prod(factors)
    der[i,j]=yprob[j]*sum(a*math.prod(factors[:k]+factors[k+1:]) for k,a in enumerate(grad))
  return joint,der
 def at(t):
  joint,der=pk(t);w=joint.sum(1);assert abs(w.sum()-1)<1e-12
  gen=np.zeros((m,m));trans=[]
  for i,x in enumerate(space):
   row=[]
   for I in groups:
    r=np.zeros(m)
    for j,y in enumerate(space):
     idx=space.index(tuple(y[k] if k in I else x[k] for k in range(3)))
     r[idx]+=joint[i,j]/w[i]
    row.append(r)
    gen[i]+=(r-np.eye(m)[i])/(1-t)
   trans.append(row)
  assert gen[~np.eye(m,dtype=bool)].min()>=0 and abs(gen.sum(1)).max()<1e-9
  return w,np.max(abs(w@gen-der.sum(1))),trans
 errs=[at(t)[1] for t in (0.,.17,.5,.92,.99999)]
 assert max(errs)<1e-9 and np.allclose(pk(0)[0].sum(1),src) and np.allclose(pk(1)[0].sum(1),yprob)
 out={}
 for S in [1,8,32,128]:
  p=src.copy()
  for s in range(S):
   a=1/(S-s);tr=at(s/S)[2];K=np.zeros((m,m))
   for i,x in enumerate(space):
    K[i]=1.
    for h,I in enumerate(groups):
     row=a*tr[i][h]+(1-a)*np.eye(m)[i]
     K[i]*=np.array([row[space.index(tuple(y[k] if k in I else x[k] for k in range(3)))] for y in space])
   assert np.min(K)>=-1e-12 and np.allclose(K.sum(1),1.)
   p=p@K
  out[S]=float(np.abs(p-yprob).sum()/2)
 assert out[128]<.01
 return dict(tv=out,max_master_error=float(max(errs)))
def check():
 data=load_data('cpu');q={};torch.manual_seed(14921)
 for arm in CFG['arms']:
  torch.manual_seed(141)
  m=GraphFlow(arm)
  a=[x[:12] for x in data]
  args=noises(a[-1],torch.Generator().manual_seed(415))
  assert not (data[-1]&~m.valid(data[0])).any()
  loss=m.loss(*a,*args);loss.backward()
  grad=nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True).item()
  assert grad>0 and all(p.grad is not None for p in m.parameters())
  tests=[]
  for i in (0.,.999999,1.):
   tests.append(m.loss(*a,args[0]*0+i,*args[1:]).item())
  for S in [1,4]:
   y=m.generate(*a[:3],S,25)
   assert not (y.bool()&~m.valid(a[0])).any() and y.max()<=1
   assert torch.equal(y,m.generate(*a[:3],S,25))
  q[arm]=dict(loss=loss.item(),grad=grad,boundaries=tests,params=sum(p.numel() for p in m.parameters()))
 y=np.array([.4,.04,.01,.03,.02,.05,.03,.42]);q['toy']={str(gs):test_law(gs,y,.022) for gs in [[[0],[1],[2]],[[0,1,2]],[[0],[1,2]]]}
 # Enumerate all self-image states under actual masked 3-axis code.
 m=GraphFlow('A3');u=torch.randn(1,1,219,dtype=torch.float64,requires_grad=True)
 possible=((torch.arange(8192)[:,None]>>torch.arange(27))&1).bool()[:,None]
 lp=m.logprob(u.expand(8192,-1,-1),possible)
 err=(lp.exp().sum()-1).abs().item();assert err<1e-10
 mm=(lp.exp()*possible[:,0]).sum(0)
 marg=m.marginals(u.float())[0,0];assert (mm-marg).abs().max()<2e-6
 z=m.draw_group(u.float().detach().expand(24000,1,-1),torch.Generator().manual_seed(232))
 tv=float((z.float().mean(0)[0]-marg.detach()).abs().max());assert tv<.02
 loss=-m.logprob(u,possible[3:4]).sum();v=torch.randn_like(u);slope=(torch.autograd.grad(loss,u)[0]*v).sum().item()
 finite=((m.logprob(u-v*1e-5,possible[3:4])-m.logprob(u+v*1e-5,possible[3:4]))/2e-5).item()
 assert abs(slope-finite)<1e-7
 # Posterior supported on 000/111 along t_z at x=y=-1, an ordinary pair.
 z=torch.zeros(1,2,219);z[...,0:3]=-80;z[...,1+1]=80
 score=z[...,3:].reshape(1,2,3,9,8);score.fill_(-80);score[...,0]=0;score[:,:,2,0,7]=0
 obs=m.draw_group(z.expand(10000,-1,-1),torch.Generator().manual_seed(149))
 freq=torch.bincount(obs[:,1,:3].sum(-1),minlength=4)/10000
 assert freq[1:3].sum()==0 and abs(freq[3].item()-.5)<.02
 q.update(self_norm_error=err,max_marginal_error=float((mm-marg).abs().max().detach()),sampling_max_marginal_error=tv,slope_error=abs(slope-finite),cojump_counts=freq.tolist())
 # Verify historical balanced groups against P189, function-level without importing training code.
 src=next(P.glob('P185_*/src/data189.py'));defs=[x for x in ast.parse(src.read_text()).body if getattr(x,'name',None) in ('group_permutation','seed','stable')]
 ns=dict(np=np,hashlib=hashlib,json=json);exec(compile(ast.Module(defs,[]),str(src),'exec'),ns)
 for n in range(1,21):
  perm=ns['group_permutation'](n); assert np.array_equal(m.group[n].numpy().flatten()[perm],np.arange(len(perm))//27)
 q['p189_random_map_verified']=20
 save(R/'cpu.json',q);print(q)
if __name__=='__main__':check()
