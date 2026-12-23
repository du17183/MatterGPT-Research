"""Small numerical checks of the actual frozen modules. No data, weights or B3 jobs."""
from pathlib import Path
from types import SimpleNamespace as NS
from collections import defaultdict,Counter
import os, sys, tempfile, subprocess
import numpy as np
root=Path(__file__).resolve().parents[1]
x=root/'slices-inverse-generation/archive'
e=x/'project/experiments'
def folder(prefix):return next(e.glob(prefix+'_*'))
p314=folder('P314');p348=folder('P348');b3=folder('P401')
sys.path[:0]=list(map(str,[root/'vendor/SLICES-v4.0.2/src',b3/'src',b3/'P403_physical_evaluation_budget',p348/'src',folder('P343')/'src',p314/'src',next((x/'early').glob('*sli2cry_p6'))/'src',e/'P30_constrained_curriculum'/'src',x/'project/p15_20261122/src',folder('P111')/'src']))
def cc(src,dest):
 dest.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run([os.getenv('CC','gcc'),'-O3','-fPIC','-shared','-fno-fast-math','-ffp-contract=off','-fno-builtin-pow',str(src),'-lm','-o',str(dest)],check=True)
cc(p314/'src/ordered_stage2.c',p314/'build/ordered_stage2.so')
cc(p348/'src/batch_reduce.c',p348/'build/batch_reduce.so')
from slices.core import SLICES
from mask30 import Masks, Prefix
from select111 import take
from kernel import Kernel
from objective_budget_validated import steps,points,BudgetController,BudgetStop
from scipy.optimize._numdiff import approx_derivative
for mod in ('mask30','constraints','select111','slices.core','kernel','derivatives','algebra','objective_budget_validated','P403_Budget_Controller'):
 f=Path(sys.modules[mod].__file__).resolve()
 print('loaded',mod,f.relative_to(root))
v=['<','Na','Cl','0','1','2','ooo','o++']
g=NS(stoi={t:i for i,t in enumerate(v)},indices={'0':0,'1':1,'2':2},labels={'ooo','o++'},elements={'Na','Cl'},headers={''},header_children=defaultdict(set),header_distance={'':0})
st=Prefix(g);m=Masks(g)
for tok,n in [('Na',7),('Cl',7),('0',3),('1',2),('ooo',1)]:
 allowed={v[i] for i in m.allowed_ids(st,n)}
 assert allowed==st.allowed(n,2) and tok in allowed
 if tok=='0':assert '2' not in allowed and '<' not in allowed
 st.append(tok)
assert '<' in {v[i] for i in m.allowed_ids(st,4)}
print('C2 dynamic endpoint, completion and EOS PASS')
k=Kernel.__new__(Kernel)
k.c=NS(d=3,n=1,ncyc=3,U=np.eye(3),c0=np.eye(3),M=np.eye(3),a=[0]*19+[3],
 i=np.arange(3),j=np.arange(3),pairs=[],weights=np.array([1.,.5,2.]),targ=np.ones(3),
 diag=np.zeros(3,dtype=bool),kc=1.,ku=1.,sig=np.array([]),cut=np.array([]))
k.c_api=None;k.sig_bond=np.ones(3);k.tr=Counter()
x0=np.array([1.,2.,3.]);h=steps(x0,np.zeros(3),np.array([1.,3.,4.]),1e-8)
assert h[0]<x0[0]<h[1]
ids=np.array([2,0,1]);z=points(x0,h,ids)
rows=np.vstack([x0,z])
values=k.evaluate(rows,'ordered')
expected=np.array([sum(float(w)*float(x-1.)**2 for x,w in zip(row,k.c.weights)) for row in rows])
assert np.array_equal(values.view('uint64'),expected.view('uint64'))
grad=np.empty(3);grad[ids]=(values[1:]-values[0])/(h-x0)[ids]
assert np.allclose(grad,[0.,1.,8.],atol=1e-6)
bc=BudgetController(4);bc.reserve(4);bc.start(1);bc.complete();bc.start(3,batch=True,perturbation=True);bc.complete();bc.end(True)
try:bc.reserve(1)
except BudgetStop:pass
else:raise AssertionError('overrun')
assert bc.used==4 and not bc.reserved
print('B3 four ordered FP64 energies, one-sided bounds, nonsequential IDs and denial at exhausted cap PASS')

sys.path[:0]=list(map(str,[folder('P65')/'src',folder('P107')/'src',root/'work/innovation-research/experiments/innovation2-i11-factorial/src', root/'vendor/SLICES-v4.0.2/MatterGPT/1_train_generate']))
from model import MatterGPT, MatterGPTConfig
from request_state_manager import SlotRegistry
from reference65 import matcher,pair
from switches import bits,loader
from pymatgen.core import Lattice,Structure
cell=Structure(Lattice.cubic(5.4),['Na','Cl'],[[0,0,0],[.5,.5,.5]])
assert pair(matcher(),cell,cell.copy())==(True,False)
a=[dict(score=1-i*.1,fingerprint=True,valid=True,P0_error=err) for i,err in enumerate([.01,.5,.15,.3])]
d=np.abs(np.arange(4)[:,None]-np.arange(4))
assert take(a,d,'D4',3,9301,'test')[0]==[0,3,2]
assert bits('auto')==(True,True,True) and loader('ordinary')=='ordinary'
for key in ('model','reference65','switches','request_state_manager'):
 print('loaded',key,Path(sys.modules[key].__file__).resolve().relative_to(root))
print('MatterGPT + B2 imports, E3 bidirectional match, D4 quality filter and MaxMin, I11 switches PASS')
