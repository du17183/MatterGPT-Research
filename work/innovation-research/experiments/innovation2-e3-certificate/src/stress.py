from paths import *
def main():
 pin();m=freeze();rng=np.random.default_rng(151225);tests=[];c=collections.Counter()
 for phase in ('b14','q01'):
  tasks,pts=data(phase)
  for mode in 'DF':
   for i,v in pts.items():
    a=prepare(m,{0:v})[0];r=Record(v,mode,m,c);b=r.ensure(c)
    assert len(a)==len(b)==r.n
    assert np.array_equal(a.lattice.matrix,b.lattice.matrix) and np.array_equal(a.frac_coords,b.frac_coords)
    assert list(a.species)==list(b.species)
  print(phase,'actual lattice + coordinates bit-exact for D,F',len(pts))
 for rep in range(36):
  raw=np.diag(rng.uniform(3.9,6.6,3))+rng.uniform(-.6,.6,(3,3))
  n=3+rep%4
  s=Structure(raw,['Na','Cl']+['O']*(n-2),rng.random((n,3)))
  t=s.copy();t.make_supercell([2+(rep%2),1,1])
  r=t.copy();r.translate_sites([0],[0.15,.1,.02])
  u=np.array([[1,1,0],[0,1,1],[0,0,1]])
  swapped=Structure(u@raw,s.species,s.cart_coords,coords_are_cartesian=True)
  change=raw.copy();change[0]*=1.2+1.e-9*(rep%3-1)
  angle=Lattice.from_parameters(4,5,6,90.,90.,95.+(rep%3-1)*1e-8)
  for name,a,b in [('same',s,s.copy()),('basis',s,swapped),('supercell',s,t),('perturbed',s,r),('length',s,Structure(change,s.species,s.frac_coords)),('angle',Structure(np.diag([4,5,6]),s.species,s.frac_coords),Structure(angle,s.species,s.frac_coords)),('different',t,Structure(raw*2,t.species,rng.random((len(t),3))))]:
   for left,right in [(a,b),(b,a)]:
    ref=int(m.fit(left,right))
    out=dict(kind=name,id=rep,reference=ref)
    for code in 'BDEF':
     p,q=Record(left,code,m,c),Record(right,code,m,c)
     out[code]=int(cmp(m,p,q,c))
     assert out[code]==ref,(code,out)
    tests.append(out)
 emit(R/'stress.csv',tests)
 print('adversarial ordered tests',len(tests),'true',sum(r['reference'] for r in tests),'errors=0')
if __name__=='__main__':main()
