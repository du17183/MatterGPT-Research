"""Post hoc solver only. Cross reduction and driver at identical fully vectorized geometry."""
from variants47 import *
from fg47 import sample
import random,inspect,textwrap
def reduce_np(q,gram,r):
    c=q.c;m=len(gram)
    terms=(gram-c.targ)**2
    terms[:,c.diag]+=4*c.kc*(c.bsig/np.sqrt(np.maximum(gram[:,c.diag],1e-10)))**12
    terms[:,~c.diag]*=c.weights[~c.diag]
    v=np.maximum(r,1e-8)
    extra=np.where(v<c.cut,4*c.ku*(c.sig/v)**12,0.)
    return np.add.accumulate(np.column_stack((np.zeros(m),terms,extra)),axis=1)[:,-1]
assert textwrap.dedent(inspect.getsource(Kernel.batch).split('        terms=(gram-c.targ)')[1]).strip()==textwrap.dedent(inspect.getsource(reduce_np).split('    terms=(gram-c.targ)')[1]).strip() or ' '.join(inspect.getsource(Kernel.batch).split('terms=(gram-c.targ)')[1].split())==' '.join(inspect.getsource(reduce_np).split('terms=(gram-c.targ)')[1].split())
def common(q,pts,method):
    gram,r=geometry(q.c,pts,'Y')
    m=len(pts);e=len(q.c.U)
    q.tr['batch_calls']+=1;q.tr['batch_trial_points']+=m
    q.tr['working_array_estimated_bytes']=max(q.tr['working_array_estimated_bytes'],m*e**2*8+8*m*(9+6*e)+gram.nbytes+r.nbytes)
    return reduce_c(q,gram,r) if method=='C' else reduce_np(q,gram,r)
def adapters(method,cache):
    class Map(MapExact):
        def evaluate(self,pts,tag):return common(self,pts,method)
    class ResidentArm(cache.kernel):
        def batch(self,pts,policy='ordered_c'):return common(self,pts,method)
    cache.byarm['fast'+method]=ResidentArm
    return bind(solve47,scipynative=bind(scipynative,MapExact=Map),map_exact=bind(generic,D01=Map))
def main():
    out=RAW/'matched';out.mkdir()
    refs=read(F/'raw/serial/summary.json');nref={}
    for fl in RAW.glob('[LR]/*_N_*/receipt.json'):
        r=read(fl);nref[r['i'],r['protocol']]=r['stage2'][0]
    assert len(nref)==168
    cache=Shared();dec=core.SLICES(relax_model='none')
    functions={k:adapters(k,cache) for k in 'CN'}
    rng=random.Random(470533);ids=list(range(84));props='physical fg denied states objective_sha x_end final_grad f_sha task warn nit'.split()
    for rep in range(3):
        rng.shuffle(ids)
        for i in ids:
            r=CASES[i];x,opt=pickle.loads((F/'raw/admission'/r['id']/'input.pkl').read_bytes())
            assert all(r['identity'][k]==v for k,v in inputsign(x,opt).items())
            prs=['native','hard'];rng.shuffle(prs);data=[]
            for pr in prs:
                arms=['BC','BN','TC','TN'];rng.shuffle(arms)
                for a in arms:
                    drive,reduce=a;engine=functions[reduce]
                    t=clock();c=process_time()
                    _,h=engine('T' if drive=='T' else 'fast'+reduce,pr,dec,x,opt,None,cache,out,r['id'])
                    cpu=process_time()-c;wall=clock()-t
                    assert cache.clean()
                    def eq(v):return all(h[k]==v[k] for k in props)
                    data.append(dict(i=i,id=r['id'],rep=rep,arm=a,protocol=pr,wall_s=wall,core_s=cpu,reference=int(eq(refs[i][pr])),vs_N=int(eq(nref[i,pr])),**{k:h[k] for k in props}))
            save(out/f'{rep}_{i}.json',data)
        print('solver round',rep,flush=True)
if __name__=='__main__':main()
