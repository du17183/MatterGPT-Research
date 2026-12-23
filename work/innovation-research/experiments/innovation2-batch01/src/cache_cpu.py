from core import *
from data import model
from architecture_pilots import SYSTEMS
from paired_decode import Packed
import inspect,types,textwrap
def main():
 torch.set_num_threads(1)
 m,hidden,*_=model('cpu')
 scope=vars(sys.modules[Packed.__module__]).copy()
 init=inspect.getsource(Packed.__init__)
 assert init.count('device="cuda"')==1
 exec(textwrap.dedent(init.replace('device="cuda"','device="cpu"')),scope)
 class Replica(Packed):pass
 Replica.__init__=scope['__init__']
 results=[]
 with torch.no_grad():
  for i,row in enumerate(read(B/'config/roster-dev-a.json')):
   p=Replica(m,6,'packed');q=Replica(m,6,'packed')
   algo=loadmod('I11')
   exec(textwrap.dedent(algo.shorten(inspect.getsource(Packed.forward))),scope)
   q.forward=scope['forward'].__get__(q)
   words=row['raw'].split()
   words=['>']+words[:next(j for j,a in enumerate(words) if a.isdecimal())]+['0']
   q.want=len(words)
   for d in [p,q]:d.prefill(torch.full((6,1),row['property']),F.one_hot(torch.tensor([SYSTEMS.index(row['phase'])]*6),7).float())
   for j,t in enumerate(words):
    x=torch.full((6,1),V[t])
    a=p.step(j,x);z=q.step(j,x)
    if j<len(words)-1:assert z is None
   assert torch.equal(a,z)
   check=sum(torch.equal(c[..., :len(words)+1,:],d[..., :len(words)+1,:]) for c,d in zip(p.cache,q.cache))
   assert check==len(p.cache)
   results.append(dict(i=i,prompt=len(words),same_logits=True,equal_layers=check));hidden.clear()
 save(B/'raw/cpu-cut-check.json',results)
 print('CPU cache exact',len(results))
if __name__=='__main__':main()
