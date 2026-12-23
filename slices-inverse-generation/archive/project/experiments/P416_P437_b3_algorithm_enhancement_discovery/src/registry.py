"""Freeze the literature, implementation, and historical-overlap register."""
from pathlib import Path
import csv
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT.parent
REG = ROOT / 'P416_research_registry'
P343 = 'P343_P347_gfnff_gradient_solver_discovery'
P352 = 'P348_P352_structure_aware_differentiation'
P357 = 'P353_P357_gfnff_nequip_optimization'
P362 = 'P358_P362_nequip_equivariant_compute_optimization'
P370 = 'P363_P370_historical_reassessment'
P386 = 'P381_P386_workload_aware_heterogeneous_scheduling'
P400 = 'P396_P400_final_second_contribution_validation'
P406 = 'P401_P406_ordered_fp64_algorithm_refinement'
P410 = 'P407_P410_final_system_integration_and_thesis_freeze'
P415 = 'P411_P415_B3_adaptive_D4_joint_optimization'
N = f'{P343}/P346_twenty_direction_pilots'

REFERENCES = {
    'MW': ('Moré & Wild, Estimating Derivatives of Noisy Simulations', 'https://www.mcs.anl.gov/~wild/papers/2012/JJMSMW11.html'),
    'SXXN': ('Shi et al., Adaptive Finite-Difference Interval Estimation', 'https://arxiv.org/abs/2110.06380'),
    'Fornberg': ('Fornberg, Generation of Finite Difference Formulas on Arbitrarily Spaced Grids', 'https://doi.org/10.1090/S0025-5718-1988-0935077-0'),
    'SciPy': ('SciPy derivative documentation', 'https://docs.scipy.org/doc/scipy/reference/generated/scipy.differentiate.derivative.html'),
    'BLNZ': ('Byrd et al., A Limited Memory Algorithm for Bound Constrained Optimization', 'https://epubs.siam.org/doi/10.1137/0916069'),
    'DES': ('Dembo et al., Inexact Newton Methods', 'https://doi.org/10.1137/0719025'),
    'ABFT': ('Huang & Abraham, Algorithm-Based Fault Tolerance for Matrix Operations', 'https://doi.org/10.1109/TC.1984.1676475'),
    'ReproBLAS': ('Berkeley ReproBLAS and Demmel et al. 2016', 'https://www2.eecs.berkeley.edu/Pubs/TechRpts/2016/EECS-2016-121.html'),
    'OneMKL': ('Intel oneMKL numerical reproducibility', 'https://www.intel.com/content/www/us/en/docs/onemkl/developer-reference-dpcpp/2025-0/numerical-reproducibility.html'),
    'Cilk': ('Blumofe & Leiserson, Scheduling Multithreaded Computations by Work Stealing', 'https://doi.org/10.1145/324133.324234'),
    'Halide': ('Ragan-Kelley et al., Halide scheduling', 'https://people.csail.mit.edu/jrk/halide-pldi13.pdf'),
    'MT': ('Moré & Thuente, Line Search Algorithms with Guaranteed Sufficient Decrease', 'https://doi.org/10.1145/192115.192132'),
    'XBN': ('Xie et al., Analysis of BFGS with Errors', 'https://arxiv.org/abs/1901.09063'),
    'GCC': ('GCC floating-point implementation', 'https://gcc.gnu.org/onlinedocs/gcc/Floating-point-implementation.html'),
    'CH': ('Carson & Higham, Accelerating the Solution of Linear Systems by Iterative Refinement in Three Precisions', 'https://doi.org/10.1137/17M1140819'),
    'ST': ('Squire & Trapp, Using Complex Variables to Estimate Derivatives of Real Functions', 'https://doi.org/10.1137/S003614459631241X'),
}

# The source field names the local intervention. No branch changes a frozen file.
CASES = [
('adaptive_step','Adaptive coordinate step','Adaptive_Step_Size','Use a bound-width scale h_i and compare with fixed and |x|-based steps.','MW,SXXN',f'{N}/N06;{P352}/src/derivatives.py','P96 stage2 single-coordinate perturbation builder','FD','Branch crossing and arbitrary unit weight','Improve error at n+1 calls. Use scale only, reserving the previous curvature/noise rule as duplicate.','4×3 states plus 4 capped endpoints','high','RUN'),
('richardson','Forward Richardson','Richardson_Analysis','Combine D(a), D(b) as (a D(b)-b D(a))/(a-b); gate by branch and measured cost.','Fornberg,SciPy',f'{P352}/P350_derivative_implementations','Second offset lane and first-order extrapolation','FD','Noise amplification and actual rounded spacing','Improve gradient error at the cost of additional evaluations.','4×3 states plus 4 capped endpoints','medium','RUN'),
('cancellation_aware','Cancellation-aware differences','Cancellation_Aware_Difference','Combine an ULP signal witness, targeted larger signed steps and active-branch audit.','MW,SXXN',f'{N}/N06;{N}/N02','Selective retry after actual objective contrast','FD','An ULP is no bound on error propagated inside F','Recover low-signal components; require total budget gain.','4×3 states plus 4 capped endpoints','medium','RUN'),
('boundary_stencil','Boundary-aware stencil','Boundary_Aware_Stencil','Use second order two-sided derivative inside and weighted one-sided at bounds, with legal offset rounding.','Fornberg,BLNZ',f'{P352}/src/derivatives.py;{N}/N04','Box checks and effective offsets','FD','Native B3 already flips sign; cutoff crossings may dominate','Test frequency of active bounds and stability of central vs one-sided templates.','4×3 states plus 4 capped endpoints','medium','RUN'),
('selective_high_order','Selective higher order','Selective_Higher_Order','Upgrade only indices with largest cheap predicted noise score; compare all-central and fixed active group.','Fornberg,MW',f'{P352}/src/derivatives.py;{N}/N09','Index-tagged subset and full gradient repair','FD','Cheap ranking may miss large truncation error','Trade some error for fewer rows than global high order.','4×3 states plus 4 capped endpoints','medium','RUN'),
('variable_scaling','Dimensionless scaling','Scaling_Analysis','x=S z and g_z=Sᵀg_x. Revisit only where box scaling can preserve physical stopping.','BLNZ',f'{N}/N19;{N}/N20','Reparametrization changes original projected gradient','FD','Native stopping in z can prematurely pass','Using the previously tested dyadic transform only is fully covered. Generic width normalization has no unchanged pgtol mapping by configuring a single scalar.','Frozen N19 and chain-rule check','low','COVERED'),
('gradient_error_certificate','Gradient error indicator','Gradient_Error_Certificate','Use |D(h)-D(2h)| plus an ULP term on the flagged subset, then spend remaining rows on stable refined coordinates.','MW,SXXN',f'{N}/N06;{N}/N10','Per-index calibration, counted repair, projected-gradient diagnostics','FD','Empirical error indicator, no guaranteed bound','Compare equal physical calls with uniform two-step and same-size fixed subsets.','4×3 states plus 4 capped endpoints','high','RUN'),
('progressive_accuracy','Stage-aware gradient accuracy','Progressive_Accuracy','Switch from scaled to audited smaller errors near the projected-gradient target; compare fixed schedule.','DES,BLNZ',f'{N}/N10;{P352}/P351_lbfgsb_integration','Control with preceding gradient signal at FG boundary','FD','Stage release can induce gradient discontinuities','Equal cap determines whether quality and termination both improve.','4×3 states plus 4 capped endpoints','medium','RUN'),
('runtime_guard','Runtime numerical guard','Runtime_Guard','Check finite/bounds and deterministic sensitive anchor rows; reserve whole scalar fallback before publishing the gradient.','ABFT,ReproBLAS',f'{P406}/P403_physical_evaluation_budget;{P406}/P402_batch_order_numerical_consistency','Sentinel probes and all-or-nothing scalar fallback','PRESERVE','Sparse guards have adversarial blind spots and consume calls','Measure detection and misses with targeted corruption and real NumPy-order counterexamples.','4×3 states × fault modes','high','RUN'),
('reproducible_reduction','Order-independent FP64 reduction','Reproducible_Reduction','Use exact integer superaccumulation as partition-invariant reference; compare fsum and left fold.','ReproBLAS',f'{P406}/P401_source_mechanism_audit/P401_Reduction_Order_Analysis.md','Replace reduction only in a separate mode','FD','Correct rounding differs from sequential left fold','Measure actual P96 term sums under shuffled rows and partitions.','4×3 real contribution vectors','medium','RUN'),
('deterministic_parallel_reduction','Deterministic parallel reduction','Deterministic_Parallel_Reduction','Explicit within-row fixed tree and row-parallel left fold across 1/2/4 cores.','OneMKL,Cilk',f'{P406}/P402_batch_order_numerical_consistency/P402_CPU_Thread_Results.csv','Parallel block terms vs row-preserving controls','PRESERVE','Fixed tree can differ from the native left fold','Quantify bitwise results, total work and CPU affinity. BLAS thread changes reused as history.','4 contexts × 1/2/4 threads','medium','RUN'),
('async_ordered_commit','Asynchronous evaluation and ordered commit','Async_Ordered_Commit','Immutable perturbation IDs, dynamic completion, all-or-nothing ordered commit.','Cilk',f'{P386}/P382_scheduler_implementation;{P406}/P402_batch_order_numerical_consistency','Below solver within a single gradient','PRESERVE','Queue overhead and late worker failures','Compare same-core synchronous and completion-order negative control.','4 contexts on 1/2/4 cores','high','RUN'),
('two_dimensional_batching','Structure × perturbation batching','Two_Dimensional_Batching','Interleave bounded blocks of independent contexts by (structure ID, axis ID).','Cilk,Halide',f'{P386}/P382_scheduler_implementation;{P406}/P404_adaptive_batch_memory','Cross-structure objective queue with isolated state','PRESERVE','PLP/numerical state cross-talk and uneven variable counts','Match worker count and physical sums across serial and per-structure parallel.','4 contexts in one cohort','high','RUN'),
('speculative_line_search','Speculative ordered line-search precomputation','Speculative_Line_Search','Replay complete prior FG request traces with fixed half/double hypotheses; speculative calls logged even on a miss.','MT,BLNZ',f'{N}/N15;{N}/N17;{P400}/P400_Maxfun_Semantics.md','Exact trial-point cache key and whole-FG reserve','PRESERVE','Candidate Wolfe acceptance may not be changed; blind speculation wastes rows','Upper bound based on bitwise trial hits in actual archived traces.','4 actual trace contexts and test FG probes','medium','RUN'),
('curvature_reliability','L-BFGS curvature pair reliability','Quasi_Newton_Curvature','Compare sᵀy with a dot-product gradient-error threshold; any update change requires a separate solver.','XBN,BLNZ',f'{N}/N14;{N}/N03','Secant admission gate; frozen Fortran solver has no public gate','FD','Suspicious pairs can be benign; rejecting loses useful curvature','Prior exact rule already executed. A new uncertain-gradient filter needs admitted B07 first.','Read original N14 receipts','low','COVERED'),
('objective_dag_fusion','Ordered objective DAG reuse','Objective_DAG_Fusion','Precompute constant sequential metric factors, vectorize exact three-field conversion; evaluate demand-only Gram rows as alternative.','Halide,GCC',f'{P406}/src/kernel.py;{P352}/src/derivatives.py;{P357}/P353_gfnff_target_build_profiling','Remove repeated Python dispatch and optionally avoid unused Gram rows','PRESERVE','BLAS path changes can break exactness; NumPy scalar arithmetic placement matters','Warm Stage 2 and full P96 speedup under the same B3 contract.','4×3 true contexts, 12 full if admitted','high','RUN'),
('jit_aot','Ordered AOT numerical kernel','JIT_AOT','Compile only FP64 metric assembly with strict FMA/reassociation control; reuse B3 term kernel and strongest NumPy assembly.','GCC,Halide',f'{P352}/src/batch_reduce.c;{P406}/src/kernel.py','AOT metric materialization, same BLAS evaluation','PRESERVE','Compiler scalar and sqrt behavior must preserve bits','Time compile and warm FG, compare with B16 NumPy.','4×3 true contexts, 12 full if admitted','high','RUN'),
('mixed_precision','Noncritical mixed precision','Mixed_Precision','Test exact post-roundtrip compression of invariant periodic coefficients and a naive FP32 negative control.','CH,GCC',f'{P406}/P404_adaptive_batch_memory;{P362}/P358_nequip_source_and_runtime_audit','Store static data compactly, restore before any FP64 objective','PRESERVE','Mere float64 upcast cannot restore lost bits','Measure byte savings and copies; require real warm benefit to expand.','4×3 states and reference round-trip bytes','low','RUN'),
('complex_step_hybrid','Complex-step hybrid','Complex_Step_Hybrid','Only analytic branch interiors admit imaginary perturbations; preserve threshold logic in real work.','ST,MW',f'{N}/N08;{P352}/src/derivatives.py','Real objective has max, norm and hard distance cutoffs','FD','Imaginary norm and ordering violate complex-step prerequisites','N08 already implemented frozen-branch hybrid and measured no benefit against analytic.','Reuse N08 proof and real P96 witness','low','COVERED'),
('cross_platform_contract','Portable numerical contract','Portability_Contract','Fingerprint SciPy/BLAS/compiler/fenv, test environment rejection separately from observed equivalence.','OneMKL,GCC,ReproBLAS',f'{P406}/P402_batch_order_numerical_consistency;{P410}/P409_performance_robustness','Preflight and verification contract','PRESERVE','Different threads is not different hardware; same bits does not imply universal portability','Test real 1/2/4 software configuration and declared rejection on unknown/fenv probe.','4 contexts and process flags; no new machine claim','medium','RUN'),
]


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest() if hasattr(hashlib, 'file_digest') else hashlib.sha256(f.read()).hexdigest()


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for row in rows for k in row)), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    rows = []
    for i, spec in enumerate(CASES, 1):
        slug,name,_,mechanism,references,overlap,edit,kind,risk,benefit,cost,priority,pre = spec
        rows.append(dict(id=f'B{i:02d}', directory=f'P{416+i}_B{i:02d}_{slug}', name=name,
                         research_question=benefit.split(';')[0], combination_mechanism=mechanism,
                         closest_related_work=' | '.join(REFERENCES[key][1] for key in references.split(',')),
                         historical_overlap=overlap, required_source_changes=edit, numerical_contract=kind,
                         correctness_risk=risk, expected_benefit=benefit, pilot_cost=cost,
                         priority=priority, preflight_decision=pre))
    write_csv(REG/'P416_20_Directions_Registry.csv', rows)
    evidence = {}
    pins = {
        P343: ['P345_twenty_algorithm_directions/P345_20_Directions_Registry.csv', 'src/common.py', *[f'P346_twenty_direction_pilots/N{n:02d}/GO_STOP_Decision.md' for n in (6,8,14,15,19)]],
        P352: ['src/derivatives.py', 'src/study.py', 'src/batch_reduce.c', 'build/batch_reduce.so', 'P352_independent_confirmation/P352_GO_STOP_Decision.md'],
        P357: ['P357_independent_confirmation/P357_GO_STOP_Decision.md'],
        P362: ['P362_independent_confirmation/P362_GO_STOP_Decision.md'],
        P370: ['P370_GO_STOP_Decision.md','src/ordered_fd.py'],
        P386: ['P382_scheduler_implementation/P382_Scheduler_Architecture.md'],
        P400: ['P400_GO_STOP_Decision.md','P400_Maxfun_Semantics.md','P400_Paired_Effects.csv'],
        P406: ['src/kernel.py','src/objective_budget.py','src/objective_budget_validated.py','P403_physical_evaluation_budget/P403_Budget_Controller.py','P406_README.md','manifests/development.json','P402_batch_order_numerical_consistency/P402_CPU_Thread_Results.csv'],
        P410: ['P410_final_thesis_experiments/P410_GO_STOP_Decision.md', 'src/kernel.py', 'src/objective_budget.py'],
        P415: ['P415_final_contribution_decision/P415_GO_STOP_Decision.md'],
    }
    for folder, files in pins.items():
        root = EX/folder
        seal = root/'SHA256SUMS'
        known = dict(reversed(line.split('  ',1)) for line in seal.read_text().splitlines() if '  ' in line) if seal.exists() else {}
        for f in files:
            path = root/f
            if not path.is_file():
                evidence[str(path.relative_to(EX))] = dict(status='MISSING', sha256=None)
                continue
            checksum = sha(path)
            expected = known.get(f, known.get('./'+f))
            if expected is None:
                expected = next((v for k,v in known.items() if k.endswith('/'+f)), None)
            evidence[str(path.relative_to(EX))] = dict(status='SEALED_MATCH' if expected==checksum else 'MISMATCH' if expected else 'HASHED_NO_ARCHIVE_ENTRY',sha256=checksum)
    (REG/'P416_Historical_Sources.json').write_text(json.dumps(evidence,indent=2)+'\n')
    (REG/'P416_Literature_Audit.md').write_text('# P416 文献与实现边界\n\n核查日期 2026-12-10。每项与历史的局部重合及可检验差异见登记表。原文提供数学或系统先例，实验观测来源于冻结 P96。\n\n'+'\n'.join(f'- {key} · [{title}]({url})' for key,(title,url) in REFERENCES.items())+'\n\n一阶有界单边差分的 Richardson 用 p=1。自适应步长沿用噪声与截断的平衡动机，不能把 ULP 稳定性当作整条物理计算的形式化上界。原生 line search 的逐步接受规则继续保留。ReproBLAS 给出分区无关精度合同的先例，B3 的原始顺序才是逐位基线。\n')
    assert all(item['status']!='MISMATCH' for item in evidence.values()), 'historical SHA mismatch'
    print('P416 registered',len(rows),'directions and',len(evidence),'historical assets')


if __name__ == '__main__':
    main()
