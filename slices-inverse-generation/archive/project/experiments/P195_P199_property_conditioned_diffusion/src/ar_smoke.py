from ar import *
import torch
x,l=token_data()
assert len(x)==24324 and max(l)<=415
net=build().eval()
y=torch.zeros((2,2))
u=net(torch.tensor([[BOS,15,29],[BOS,15,30]]),prop=y,sym=torch.zeros((2,7)))[0]
torch.testing.assert_close(u[0,:2],u[1,:2],atol=1e-6,rtol=1e-5)
z=generate(net,y,["Si"],True,"smoke",16)
assert len(z)==2 and all(t["atom_labels"]==["Si"] for t in z)
print("PASS 24324 native vocabulary rows, exact known atoms, suffix-causal outputs, frozen C2 API")
