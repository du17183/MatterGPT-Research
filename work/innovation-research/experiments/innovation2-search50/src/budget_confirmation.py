"""Run full paired conditional queues under a declared physical K/V storage cap."""
import csv
from itertools import product
import json
from time import perf_counter, sleep


def pack(grid, prefix, limit, mode, horizon=416, lanes=None):
    per_token=2*8*2*512*4
    lp=prefix+1
    pairs=list(product(range(grid),repeat=2))
    pending=[]

    def cost(ids):
        if mode!="compact_prefix":
            return len(ids)*horizon*per_token
        p=len({pairs[i][0] for i in ids})
        s=len({pairs[i][1] for i in ids})
        return (len(ids)*(horizon-lp)*per_token+(p+s)*lp*(per_token//2)+len(ids)*16)

    chunks=[]
    for i in range(len(pairs)) if lanes is None else lanes:
        if pending and cost(pending+[i])>limit:
            chunks.append(pending)
            pending=[]
        pending.append(i)
        if cost(pending)>limit:
            raise ValueError("Budget cannot hold one request")
    if pending:
        chunks.append(pending)
    return chunks


def publish_live(args,load_queue,operate,sync):
    mode=args.pipeline_mode
    if len(args.kv_budget_mib)!=1 or args.workload not in ('natural','completion','late'):
        raise ValueError('Live generation needs one KV limit and one workload')
    limit=args.kv_budget_mib[0]*2**20
    emitted=[]
    for pool in args.pool_id:
        while args.pool_limit and sum(not (args.credit_dir/key).exists() for key in emitted)>=args.pool_limit:
            sleep(.025)
        target,prompt=load_queue(pool,args.workload)
        seed=args.seed+113*pool
        requests=[]
        batches=pack(args.grid,len(prompt),limit,mode)
        sync()
        t0=perf_counter()
        total_kv=0
        for ids in batches:
            outcomes,metrics=operate(target,prompt,seed,mode,lane_ids=ids)
            total_kv=max(total_kv,metrics['cache_allocated_bytes'])
            if total_kv>limit:
                raise RuntimeError('actual KV limit exceeded')
            for x in outcomes:
                record=dict(**x,request_id=f'LIVE-{pool}-{x["id"]}',target_id=target['structure_group'],
                    target_composition=target['composition'],native_parse=x['native'],reconstruction_seed=48097400+pool*16+x['id'],
                    forward=x['tokens'],seed=9301,sampling_seed=seed)
                record['condition']={'formation_energy_per_atom':x['condition']}
                requests.append(record)
        stamp=dict(start=t0,end=perf_counter(),batches=len(batches),requests=len(requests),max_kv=total_kv,
                   model='frozen seed 9301',mode=mode,workload=args.workload,partition='locally screened reserve')
        key=f'pool_{pool:03d}'
        temp=args.output/f'{key}.tmp'
        temp.write_text(json.dumps(dict(metrics=stamp,requests=requests),indent=2)+'\n')
        temp.replace(args.output/f'{key}.json')
        emitted.append(key)


def run(args,load_queue,operate,sync,depth_exhausted):
    rows=[]
    modes=("dense","branch","compact_prefix")
    if args.reserve_suffix:
        modes+=("elastic_branch","elastic_compact_prefix")
    if args.elastic_overflow=="compare":
        if not args.reserve_suffix:
            raise ValueError("Overflow comparison requires an elastic suffix size")
        modes=("elastic_branch","elastic_compact_prefix",
               "selective_elastic_branch","selective_elastic_compact_prefix")
    works=[w for w in ("natural","completion","late") if args.workload in (w,"all")
           or (args.workload=="both" and w!="late")]

    def one(mode,seed,target,prompt,cap):
        a=[]
        b=[]
        return_overflows=mode.startswith("selective_") or args.elastic_overflow=="unfinished"
        mode=mode.removeprefix("selective_")
        elastic=mode.startswith("elastic_")
        mode=mode.removeprefix("elastic_")
        horizon=min(416,len(prompt)+1+args.reserve_suffix) if elastic else 416
        chunks=pack(args.grid,len(prompt),cap,mode,horizon)
        scheduled_batches=len(chunks)
        fallbacks=0
        retry_requests=0
        aborted_peak=0
        unresolved=[]
        sync()
        t=perf_counter()
        try:
            for ids in chunks:
                output,row=operate(target,prompt,seed,mode,lane_ids=ids,horizon=horizon,
                                   return_overflows=elastic and return_overflows)
                for job in output:
                    if job["status"]=="KV_OVERFLOW":
                        unresolved.append(job["id"])
                    else:
                        a.append(job)
                b.append(row)
        except depth_exhausted as overflow:
            if not elastic:
                raise
            fallbacks=1
            aborted_peak=max(int(overflow.args[0]),max((row["cache_allocated_bytes"] for row in b),default=0))
            a=[]
            b=[]
            chunks=pack(args.grid,len(prompt),cap,mode,416)
            retry_requests=sum(map(len,chunks))
            for ids in chunks:
                output,row=operate(target,prompt,seed,mode,lane_ids=ids)
                a.extend(output)
                b.append(row)
        if unresolved:
            fallbacks=1
            retry_requests=len(unresolved)
            for ids in pack(args.grid,len(prompt),cap,mode,416,lanes=unresolved):
                output,row=operate(target,prompt,seed,mode,lane_ids=ids)
                a.extend(output)
                b.append(row)
            a.sort(key=lambda job:job["id"])
        assert [job["id"] for job in a]==list(range(args.grid**2))
        peak=max(aborted_peak,max(row["cache_allocated_bytes"] for row in b))
        if peak>cap:
            raise ValueError(f"Observed {mode} K/V allocation exceeded {cap}")
        wall=perf_counter()-t
        return a,dict(wall_s=wall,decode_and_prefill_s=sum(x["wall_s"] for x in b),
                      prefill_s=sum(x["prefill_s"] for x in b),batches=len(b),scheduled_batches=scheduled_batches,
                      peak_allocated_kv_bytes=peak,
                      native=sum(x["native"] for x in a),requests=len(a),fallbacks=fallbacks,
                      retry_requests=retry_requests)

    for pool_index in args.pool_id:
        for windex,work in enumerate(works):
            target,prompt=load_queue(pool_index,work)
            for budget in args.kv_budget_mib:
                cap=budget*2**20
                for mode in modes:
                    one(mode,args.seed+931,target,prompt,cap)
                for rep in range(args.scans):
                    off=rep%len(modes)
                    order=modes[off:]+modes[:off]
                    seed=args.seed+pool_index*113+windex*9991+rep
                    dat={}
                    agg={}
                    for mode in order:
                        dat[mode],agg[mode]=one(mode,seed,target,prompt,cap)
                    ref=dat[modes[0]]
                    for mode in modes:
                        output=dat[mode]
                        agreed=sum(x["id"]==y["id"] and x["rng_sha256"]==y["rng_sha256"] and
                            x["status"]==y["status"] and x["output_sha256"]==y["output_sha256"]
                            for x,y in zip(ref,output,strict=True))
                        row=dict(pool=pool_index,target=target["structure_group"],workload=work,prefix=len(prompt),
                                 budget_mib=budget,repeat=rep,mode=mode,paired_equal=agreed,**agg[mode])
                        rows.append(row)
                        fname=f"{pool_index:02d}-{work}-{budget}-{rep}-{mode}.json"
                        (args.output/fname).write_text(json.dumps(output,indent=2)+"\n")
                        print(json.dumps(row),flush=True)
                    with (args.output/"metrics.csv").open("w") as f:
                        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
                        writer.writeheader()
                        writer.writerows(rows)
    (args.output/"scope.json").write_text(json.dumps(dict(budget_kind="measured K/V tensor allocation limit, not device-wide limit",
        throughput_scope="all prefill, C2 and continuation batches, no P96/DFT",seed=args.seed,grid=args.grid,
        elastic_initial_suffix=args.reserve_suffix,elastic_overflow=args.elastic_overflow),indent=2)+"\n")
