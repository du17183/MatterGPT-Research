"""Generate a phase-instrumented clone for independent P409 cold/profile probes."""
from p400_common import OUT

def once(s, old, new):
    assert s.count(old)==1,old
    return s.replace(old,new)

def prepare():
    root=OUT/"src"
    profile=OUT/"reproduction/profile_sources"
    profile.mkdir(exist_ok=False)
    obj=(root/"objective_budget.py").read_text()
    obj=once(obj,'    native_bad=0\n','    native_bad=0\n    objective_base_s=objective_perturb_s=setulb_wall_s=0.\n')
    obj=once(obj,'        nonlocal request,accepted,accepted_count\n        opt_core(*args)',
                  '        nonlocal request,accepted,accepted_count,setulb_wall_s\n        t0=perf_counter()\n        opt_core(*args)\n        setulb_wall_s+=perf_counter()-t0')
    obj=once(obj,'        nonlocal physical_native,native_bad\n',
                  '        nonlocal physical_native,native_bad,objective_base_s,objective_perturb_s\n')
    obj=once(obj,'        try:\n            y=fun()\n',
                  '        objective_started=perf_counter()\n        try:\n            y=fun()\n')
    obj=once(obj,'            raise\n        bad=int(np.count_nonzero',
                  '            raise\n        finally:\n'
                  '            if perturbation: objective_perturb_s+=perf_counter()-objective_started\n'
                  '            else: objective_base_s+=perf_counter()-objective_started\n'
                  '        bad=int(np.count_nonzero')
    obj=once(obj,'    summary=dict(**sums,x0_sha=', '''    summary=dict(**sums,profile_base_objective_s=objective_base_s,
        profile_perturbation_objective_s=objective_perturb_s,profile_fortran_setulb_s=setulb_wall_s,
        profile_solver_and_fd_overhead_s=max(0.,elapsed-objective_base_s-objective_perturb_s-setulb_wall_s),
        x0_sha=''')
    (profile/"objective_budget.py").write_text(obj)
    worker=(root/"p96_worker_audited.py").read_text()
    worker=once(worker,'    import torch\n','    import torch\n    from pymatgen.core import Structure\n')
    worker=once(worker,'        calc.calculate=obs_calc;core.fmin_l_bfgs_b=fit\n','''        write_orig=Structure.to
        def write_structure(structure,*args,**kw):
            name=kw.get("filename")
            observed=bool(name and str(name).endswith(".cif") and Path(name).is_relative_to(d))
            start=perf_counter()
            try:
                return write_orig(structure,*args,**kw)
            finally:
                if observed:
                    calls["cif_write_s"]+=perf_counter()-start
        Structure.to=write_structure
        calc.calculate=obs_calc;core.fmin_l_bfgs_b=fit
''')
    worker=once(worker,'        finally:calc.calculate=calc_orig;core.fmin_l_bfgs_b=orig_fit\n',
                      '        finally:calc.calculate=calc_orig;core.fmin_l_bfgs_b=orig_fit;Structure.to=write_orig\n')
    (profile/"p96_worker_audited.py").write_text(worker)
    staged=(root/"staged400.py").read_text()
    staged=once(staged,'OUT/"src/p96_worker_audited.py"','OUT/"reproduction/profile_sources/p96_worker_audited.py"')
    (profile/"staged400.py").write_text(staged)
    for f in profile.glob("*.py"):
        compile(f.read_text(),str(f),"exec")

if __name__=="__main__":
    prepare()
