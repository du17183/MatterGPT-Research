"""The new execution wrappers share one frozen CPU P96 runtime."""
from pathlib import Path
from functools import lru_cache
from time import monotonic,process_time,perf_counter,sleep
from resource import getrusage,RUSAGE_SELF,RUSAGE_CHILDREN
from collections import Counter
import faulthandler
import importlib.metadata as metadata
import os,sys,json,traceback
from common438 import R,digest,read,put


def mirror_setup():
    file=R/'runtime/mirror.path'
    if not file.is_file():return lambda:None
    mirror=Path(file.read_text().strip())
    assert (mirror/'transformers/__init__.py').is_file() and 'transformers' not in sys.modules
    sys.path.insert(0,str(mirror))
    cls=metadata.FastPath
    prior=cls.__new__
    cls.__new__=staticmethod(lru_cache(maxsize=1024)(prior.__wrapped__))
    def restore():
        cls.__new__=staticmethod(prior)
        import transformers
        assert Path(transformers.__file__).is_relative_to(mirror)
    return restore


def rss_current():
    return next((int(x.split()[1]) for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('VmRSS:')),None)


def worker(folder):
    faulthandler.enable()
    begun=monotonic()
    assert os.environ['CUDA_VISIBLE_DEVICES']==''
    restore=mirror_setup()
    faulthandler.dump_traceback_later(45,repeat=True)
    import numpy as np
    import scipy
    import torch
    from threadpoolctl import threadpool_info,threadpool_limits
    from slices import core
    from reconstruction_backend import ReconstructionBackend,CpuGeometry
    from study import digest as array_digest
    import objective_budget_validated as frozen
    torch.set_num_threads(1)
    e=ReconstructionBackend(folder);e.geometry=CpuGeometry(folder,e.config)
    dec=e.geometry.original.DECODER
    orig_fit=core.fmin_l_bfgs_b
    calc=dec.relaxer.relax_calc;calculate=calc.calculate
    restore()
    faulthandler.cancel_dump_traceback_later()
    put(folder/'startup.json',dict(seconds=monotonic()-begun,peak_rss_kib=getrusage(RUSAGE_SELF).ru_maxrss,
        affinity=sorted(os.sched_getaffinity(0)),python=sys.version,torch=torch.__version__,numpy=np.__version__,scipy=scipy.__version__,blas=threadpool_info(),
        kernel=str(Path(frozen.__file__).with_name('kernel.py')),driver=str(Path(frozen.__file__))))
    (folder/'ready').touch()
    inbox=folder/'inbox'
    while not (R/'runtime/stop_workers').exists():
        files=sorted(inbox.glob('*.json'))
        if not files:sleep(.06);continue
        task=files[0];job=read(task);task.rename(task.with_suffix('.claimed'))
        dest=Path(job['folder']);mode,arm=job['mode'],job['arm']
        for thread in Path('/proc/self/task').iterdir():
            try:
                os.sched_setaffinity(int(thread.name),set(job['cores']))
            except ProcessLookupError:
                pass
        calls=Counter();stages=[];forces={}
        def observed_force(*a,**k):
            s=perf_counter()
            try:
                result=calculate(*a,**k)
                h=calc.results
                calls['force_calls']+=1
                forces['last_nequip']={n:array_digest(h[n]) for n in ('energy','forces','stress') if n in h}
                return result
            finally:calls['force_s']+=perf_counter()-s
        def fit(fn,x,**options):
            index=len(stages)
            if arm=='original':
                ans=frozen.run_fit(fn,x,options,dec,mode+'_original',orig_fit,job['id'],dest,True,index)
            else:
                from execution438 import run_fit
                ans=run_fit(fn,x,options,dec,mode,arm,orig_fit,job['id'],dest,index,job)
            a,b,c,audit=ans;stages.append(audit)
            if audit.get('failure'):raise FloatingPointError(audit['failure'])
            return a,b,c
        rss=rss_current();previous=getrusage(RUSAGE_SELF);child=getrusage(RUSAGE_CHILDREN)
        faulthandler.dump_traceback_later(48)
        clocks=monotonic();process=process_time()
        with threadpool_limits(limits=job.get('blas',1),user_api='blas'):
            try:
                calc.calculate=observed_force
                core.fmin_l_bfgs_b=fit
                if arm=='profile':
                    from profile438 import profile
                    result=profile(e,job,dest)
                else:
                    result=e.reconstruct(job['raw'],seed=job['seed'],index=0,folder=dest,required_eos=job['eligible'])
            except Exception as ex:
                result=dict(status='WORKER_EXCEPTION',error=repr(ex),trace=traceback.format_exc())
            finally:
                core.fmin_l_bfgs_b=orig_fit
                calc.calculate=calculate
                faulthandler.cancel_dump_traceback_later()
        wall=monotonic()-clocks
        thread_masks = {}
        for thread in Path('/proc/self/task').iterdir():
            try:
                thread_masks[thread.name]=sorted(os.sched_getaffinity(int(thread.name)))
            except ProcessLookupError:
                pass
        c=getrusage(RUSAGE_CHILDREN); self=getrusage(RUSAGE_SELF)
        process_s=process_time()-process
        child_s=(c.ru_utime+c.ru_stime)-(child.ru_utime+child.ru_stime)
        cf=result.get('cif') or result.get('diagnostics',{}).get('diagnostic_cif')
        put(dest/'receipt.json',dict(case=job['id'],arm=arm,mode=mode,status=result['status'],result=result,cif=cf,
            cif_sha=digest(cf) if cf else None,optimizer=stages,native_forces=forces,wall_s=wall,cpu_s=process_s+child_s,
            process_cpu_s=process_s,child_cpu_s=child_s,rss_start_kib=rss,rss_end_kib=rss_current(),peak_rss_kib=self.ru_maxrss,
            minor_faults=self.ru_minflt-previous.ru_minflt,major_faults=self.ru_majflt-previous.ru_majflt,
            voluntary_switches=self.ru_nvcsw-previous.ru_nvcsw,involuntary_switches=self.ru_nivcsw-previous.ru_nivcsw,
            cpus=job['cores'],thread_masks=thread_masks,blas=job.get('blas',1),cold_job=not (folder/'warm').exists(),force_calls=calls['force_calls'],force_s=calls['force_s']))
        (folder/'warm').touch()


if __name__=='__main__':worker(Path(sys.argv[1]))
