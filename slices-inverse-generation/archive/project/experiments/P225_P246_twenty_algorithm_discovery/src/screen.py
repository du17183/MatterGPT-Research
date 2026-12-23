"""Run predeclared falsification checks on actual public data and archived outputs."""
from collections import Counter
from itertools import combinations
import csv
import math
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import logsumexp, rel_entr
from scipy.stats import spearmanr
import torch
from torch import nn
from torch.nn import functional as F

from campaign import (
    AUDIT, C2, CP, DATA, E, LABELS, TOKENS, WINDOW, ar, as_words, check_locks, composition,
    dump, features, key, load, read_rows, replay, sha, write_csv,
)
from gain179 import forest_form, neg, subgroup, switch
from mask30 import Masks, Prefix

def items(rel):
    with (E/rel).open() as f:
        return list(csv.DictReader(f))

def mean(a):
    return float(np.mean(a))

def spearman(a,b):
    v=float(spearmanr(a,b).statistic)
    return v if math.isfinite(v) else None

def select(indices, rows, label, n):
    return sorted(indices, key=lambda i:key(label,rows[i]["id"]))[:n]

def array_prob(z):
    return np.exp(z - logsumexp(z,axis=-1,keepdims=True))

def sequence_score(z,t):
    q=z.log_softmax(-1)
    return float(q.gather(-1,t[...,None]).sum())

def graph_invariants(n, edges):
    _, components, winds=forest_form(n,edges)
    inv=tuple(sorted((len(subgroup(tuple(winds[c]))[0]),subgroup(tuple(winds[c]))[1]) for c in set(components)))
    degree=[0]*n
    counts=Counter()
    for u,v,t in edges:
        degree[u]+=1
        degree[v]+=1
        counts[tuple(sorted((u,v)))]+=1
    return [len(edges),len(set(components)),inv,sorted(degree),sorted(counts.values())]

def main():
    started=perf_counter()
    check_locks()
    torch.set_num_threads(2)
    rows=list(read_rows())
    labels=np.load(LABELS)
    y=labels["y"]
    train=labels["Train"].tolist()
    val=select(labels["Validation"].tolist(),rows,"P225 common screen",96)
    z=tuple(np.round(y[val],9).ravel())
    assert np.isfinite(z).all()
    tr=y[train]
    result={}
    def put(i,kind,unit,**metrics):
        result[i]=dict(check=kind,unit=unit,**metrics)
        print(i,kind,{k:v for k,v in metrics.items() if k!="source"},flush=True)

    # Use structure digests as identity, rather than approximate formula or proxy scores.
    p76="P76_bidirectional_structure_property_mattergpt/evaluators/cif_keyed_predictions.csv"
    proxy=items(p76)
    dft={r.get("CIF_sha"):i for i,r in enumerate(rows) if r.get("CIF_sha")}
    matched=[(dft[r["cif_sha"]],r) for r in proxy if r["cif_sha"] in dft]
    cross=[(i,r) for i,r in matched if r.get("target","") and r.get("P0","") and abs(float(r["target"])-y[i,0])<1e-6]
    put("I01","真实 CIF SHA 连接审计","CIF",source=p76,p76_rows=len(proxy),exact_hash_join_rows=len(matched),
        exact_hash_join_unique=len({i for i,r in matched}), exact_reference_value_not_disagreeing=len(cross),
        matched_dual_independent_alignment=0,reason="P76 此表只有 P0 形成能预测，没有 ALIGNN 独立带隙或冻结的自变量。")
    if cross:
        res=[float(r["P0"])-float(y[i,0]) for i,r in cross]
        write_csv(AUDIT/"p0_single_property_link.csv", [
             dict(residual=rr,source_id=rows[i]["id"],cif_sha=row["cif_sha"],trusted_training_arm=False)
             for (i,row),rr in zip(cross,res,strict=True)])
    tol=np.array([.35,.50])
    support=((abs(y[val,None]-tr[None])<=tol).all(-1)).sum(-1)
    narrow=((abs(y[val,None]-tr[None])<=tol/2).all(-1)).sum(-1)
    intervals=np.column_stack((y[val]-tol,y[val]+tol))
    midpoint=(intervals[:,:2]+intervals[:,2:])/2
    assert np.max(abs(midpoint-y[val]))<1e-12
    put("I02","实目标区间几何","真实参考目标",targets=len(val),fixed_width_midpoint_error=float(np.max(abs(midpoint-y[val]))),
        fixed_halfwidth_median_support=float(np.median(support)), half_width_median_support=float(np.median(narrow)),
        targets_support_changed=int((support!=narrow).sum()), below_eight_support_full=int((support<8).sum()),
        below_eight_support_half=int((narrow<8).sum()))
    # True property losses on simple composition-only features. No pretending they
    # are a decomposition of the MatterGPT joint decoder gradient.
    elems=sorted({e for i in val for e in rows[i]["atoms"]})
    xx=np.array([[r["atoms"].count(e)/len(r["atoms"]) for e in elems] for r in [rows[i] for i in val]])
    X=torch.tensor(xx,dtype=torch.float64)
    Y=torch.tensor((y[val]-labels["loc"])/labels["scale"],dtype=torch.float64)
    g=[]
    post_inner=[]
    for batch in torch.arange(len(X)).reshape(-1,8):
        grads=[]
        for task in range(2):
            w=torch.zeros(X.shape[1],dtype=torch.float64,requires_grad=True)
            loss=F.mse_loss(X[batch]@w,Y[batch,task])
            grads.append(torch.autograd.grad(loss,w)[0])
        a,b=grads
        inner=a@b
        assert b.norm()>0
        corrected=a-inner.clamp(max=0)*b/b.square().sum()
        assert corrected@b>=min(0.,float(inner))-1e-12
        g.append(float(F.cosine_similarity(a,b,dim=0)))
        post_inner.append(float(corrected@b))
    put("I03","真实两目标监督的线性梯度诊断","同批8结构",
        batches=len(g), conflicting=sum(v<0 for v in g), mean_cosine=mean(g),minimum_postprojection_dot=min(post_inner),
        scope="组成线性代理任务的梯度，联合语言模型没有该梯度分解。")
    scales={}
    if cross:
        errors=np.asarray([float(r["P0"])-y[i,0] for i,r in cross])
        rho, huber=abs(errors),np.minimum(abs(errors),.35)
        scales=dict(observed_e_residual_mae=mean(rho),capped_abs_035=mean(huber), n_greater_than_035=int((rho>.35).sum()))
    put("I04","清点真实误差与缺失掩码, 不拟合伪标签权重","真实 CIF",
        source=p76, eligible_p0_e_pairs=len(cross),no_independent_b_pseudo=True,
        n_p76_without_exact_calibration=len(proxy)-len(cross),**scales)

    lengths=np.array([len(r["atoms"])+3*len(r["raw_edges"])+1 for r in rows])
    dft_loc=(y-labels["loc"])/labels["scale"]
    put("I05","二维支持度与普通长度课程对照","参考目标",targets=len(val),
        support_p10_med_p90=np.quantile(support,[.1,.5,.9]).tolist(),
        corr_support_len=spearman(support,lengths[val]),corr_support_gap=spearman(support,y[val,1]),
        inverse_weight_ess=float((sum(1/(support+1)))**2/sum(1/(support+1)**2)))
    torch.manual_seed(22506)
    base=ar.load(CP,"cpu")
    net=nn.Linear(2,24)
    gain=nn.Linear(24,4)
    A=nn.Linear(4,12,bias=False)
    B=nn.Linear(12,len(TOKENS),bias=False)
    nn.init.zeros_(B.weight)
    e=torch.tensor(dft_loc[val[:4]],dtype=torch.float32)
    x=torch.tensor([[ar.BOS]+[ar.rng_vocab[w] for w in rows[i]["atoms"][:1]] for i in val[:4]])
    base.eval()
    with torch.no_grad():
        orig=base(x,prop=e,sym=torch.zeros(len(e),7))[0][:,-1]
    candidate=orig + B(A(gain(net(e).tanh())))
    assert torch.equal(orig,candidate)
    (candidate.square().mean()).backward()
    assert B.weight.grad is not None and torch.isfinite(B.weight.grad).all()
    assert not gain.weight.grad.abs().any()
    with torch.no_grad():
        B.weight.add_(-.05 * B.weight.grad)
    output=orig+B(A(gain(net(e).tanh())))
    output.square().mean().backward()
    assert gain.weight.grad is not None and torch.isfinite(gain.weight.grad).all()
    put("I06","真实冻结 logits 上接条件低秩残差并反传","CPU真实前缀",queries=len(e),
        zero_anchor_bitwise=True,first_step_condition_gradient_zero=True,after_nonzero_readout_condition_grad_norm=float(gain.weight.grad.norm()))

    shift=np.array([.20,.25])
    queries=y[val]+shift
    near=(abs(queries-y[val])<=tol).all(-1)
    moved=((abs(queries[:,None]-tr[None])<=tol).all(-1)).sum(-1)
    far=((abs(y[val]+[.70,1.0]-y[val])<=tol).all(-1))
    assert near.all() and not far.any()
    put("I07","条件干预的近窗兼容与远窗拒绝","真实参考目标",targets=len(val),near_compatible=int(near.sum()),
        far_compatible=int(far.sum()),support_below_eight_after_shift=int((moved<8).sum()),
        definition="只检查定义的真实标签兼容性，未复开 PARL 或填入假标签。")

    hist38="P38_token_level_diversity_attribution/data/counterfactual_per_branch.csv"
    credit=items(hist38)
    gdf=Counter((r.get("category"),r.get("action_role"),r.get("reasonable")) for r in credit)
    put("I08","重读真实逐 Token 干预端点，不从注意力推出因果","P38 分支",source=hist38,
        n=len(credit),prefixes=len({r["prefix_id"] for r in credit}),
        branches_with_joint_independent_labels=sum("formation_energy_dft" in r and "bandgap_dft" in r for r in credit),
        per_stage_status={" / ".join(k):v for k,v in gdf.items()})

    view_meta=[]
    with torch.inference_mode():
        for i in val[:40]:
            r=rows[i]
            edges=tuple((u,v,tuple(t)) for u,v,t in r["raw_edges"])
            k=len(edges)//2
            if k<2 or len(set(edges[:k]))<2:
                continue
            moved=tuple(reversed(edges[:k]))+edges[k:]
            assert sorted(edges)==sorted(moved) and set(edges[:k])==set(moved[:k])
            a=[ar.rng_vocab[w] for w in as_words((),r["atoms"],edges)]+[ar.EOS]
            b=[ar.rng_vocab[w] for w in as_words((),r["atoms"],moved)]+[ar.EOS]
            if a==b:
                continue
            j=len(r["atoms"])+3*k
            assert a[j]==b[j] and a[j]!=ar.EOS
            ma= Masks(C2)
            af,aa,av=replay(a,ma)
            bf,ba,bv=replay(b,ma)
            assert not av and not bv and set(aa[j])==set(ba[j]) and af[j]==bf[j]
            x=torch.tensor([[ar.BOS]+t[:-1] for t in (a,b)])
            p=torch.tensor([dft_loc[i].tolist()]*2,dtype=torch.float32)
            v=base(x,prop=p,sym=torch.zeros(2,7))[0].double()
            aa=list(sorted(aa[j]))
            ab=v[:,j,aa].numpy()
            dist=array_prob(ab)
            js=float(.5*rel_entr(dist,dist.mean(0)).sum())
            ll=[sequence_score(v[q],torch.tensor(t)) for q,t in enumerate((a,b))]
            probs=np.exp(np.array(ll)-logsumexp(ll))
            assert abs(probs.sum()-1)<1e-10
            view_meta.append(dict(id=r["id"],non_eos_position=j,allowed=len(aa),js=js,
                equiv_view_log_a=ll[0],equiv_view_log_b=ll[1],effective_orbit_size=1/float((probs**2).sum()),
                marginal_advantage_nats=float(logsumexp(ll)-math.log(2)-mean(ll))))
    write_csv(AUDIT/"equivalent_prefix_replay.csv",view_meta)
    put("I09","两种合法边序冻结序列真似然","严格视图对",pairs=len(view_meta),
        mean_jensen_gap=mean([r["marginal_advantage_nats"] for r in view_meta]),
        mean_ess=mean([r["effective_orbit_size"] for r in view_meta]),scope="有限两视图；未计完整等价轨道。")
    put("I10","非 EOS 同状态合法支持冻结推理","严格前缀",
        pairs=len(view_meta), js_mean=mean([r["js"] for r in view_meta]), identical_support=len(view_meta),
        scope="同结构边顺序试验，未执行视图一致性训练。")
    event_lengths=np.array([len(rows[i]["raw_edges"])*3 for i in val])
    assert (event_lengths%3==0).all()
    assert not {composition(rows[i]["atoms"]) for i in train}&{composition(rows[i]["atoms"]) for i in val}
    put("I11","真实事件边界及组成阻断","参考材料",n=len(val),complete_events=int(event_lengths.sum()/3),
        atoms_eos_tokens=int((lengths[val]-event_lengths).sum()),validation_composition_intersections=0)

    phase_counts=Counter()
    boundary_abs_diff=[]
    conditional_ce_gap=[]
    allowed_fraction=[]
    illegal=[]
    first_half_uncovered=[]
    with torch.inference_mode():
        for i in val:
            r=rows[i]
            tokens=[ar.rng_vocab[w] for w in as_words((),r["atoms"],r["raw_edges"])]+[ar.EOS]
            ff,allowed,bad=replay(tokens,Masks(C2))
            illegal.extend((r["id"],*x) for x in bad)
            for x in ff:
                phase_counts.update([int(x[:6].index(1))])
            j=len(r["atoms"])+3*(len(r["raw_edges"])//2)
            first_half_uncovered.append(ff[j][7])
            if len(conditional_ce_gap)<24 and not bad:
                p=torch.tensor(dft_loc[i][None],dtype=torch.float32)
                X=torch.tensor([[ar.BOS,*tokens[:-1]]])
                term=base(X,prop=p,sym=torch.zeros(1,7))[0][0].double()
                mask=torch.zeros_like(term,dtype=torch.bool)
                for k,aa in enumerate(allowed):
                    mask[k,list(aa)]=True
                term_valid=term.masked_fill(~mask,-torch.inf)
                j_full,j_valid=term.logsumexp(-1),term_valid.logsumexp(-1)
                nll=F.cross_entropy(term,torch.tensor(tokens),reduction="none")
                legalnll=F.cross_entropy(term_valid,torch.tensor(tokens),reduction="none")
                boundary_abs_diff.append(float((nll-legalnll+j_valid-j_full).abs().max()))
                conditional_ce_gap.append(float((nll-legalnll).mean()))
                allowed_fraction.append(float(mask.double().mean()))
    put("I12","真实目标前缀特征追踪","真实参考材料",rows=len(val), phases=dict(phase_counts),
        illegal_reference_tokens=len(illegal))
    max_err=max(boundary_abs_diff)
    assert max_err<1e-5
    put("I13","原生 C2 mask 真实 logits 归一化","真实参考材料",
        rows_replayed=len(val),rows_with_logits=len(boundary_abs_diff),illegal_reference_tokens=len(illegal),
        invalid_events=illegal,algebra_max_error=max_err,mean_illegal_mass_penalty_nats=mean(conditional_ce_gap),
        mean_vocabulary_fraction_allowed=mean(allowed_fraction))
    put("I14","半程未覆盖难度与长度基线","真实参考材料", n=len(val),
        median_uncovered_atoms=float(np.median(first_half_uncovered)*20),
        spearman_uncovered_length=spearman(first_half_uncovered,lengths[val]))
    histprefix=E/"P216_P220_ar_fixed_k2/data/discovery/raw.jsonl"
    with histprefix.open() as f:
        import json
        old=[json.loads(r) for r in f]
    suffix_index={}
    for i in train:
        r=rows[i]
        n=len(r["atoms"])
        if not r["raw_edges"]:
            continue
        value=tuple(as_words((),r["atoms"],r["raw_edges"])[:n+3])
        suffix_index.setdefault(value,[]).append(i)
    compatible=0
    prefixmatches=0
    checked=0
    for rec in old:
        text=rec.get("raw_slices","")
        atoms=rec.get("atom_symbols",[])
        if not atoms or not text or len(text.split())<len(atoms)+3:
            continue
        prefix=tuple(text.split()[:len(atoms)+3])
        s=Prefix(C2)
        pm=Masks(C2)
        if not all_head_legal(s,pm,prefix):
            continue
        checked+=1
        support=suffix_index.get(prefix,[])
        prefixmatches+=bool(support)
        reference=np.array([rec["condition"]["formation_energy_per_atom"],rec["reference_gap"]])
        compatible+=bool(support and ((abs(y[support]-reference)<=tol).all(-1)).any())
    put("I15","旧自然生成前缀重放与真实同 Token 后缀连接","真实生成前缀",source=str(histprefix),
        historical_requests=len(old),c2_first_edge=checked,train_suffix_same_prefix=prefixmatches,
        train_suffix_also_in_property_window=compatible,
        scope="固定原训练序列的一个见证子集，未把未匹配视为不合法。")
    for i in val:
        r=rows[i]
        n=len(r["atoms"])
        edges=tuple((u,v,tuple(t)) for u,v,t in r["raw_edges"])
        ident=graph_invariants(n,edges)
        rng=np.random.default_rng(int(key("P225 graph invariance",r["id"])[:15],16))
        pi=rng.permutation(n)
        phi=[tuple(map(int,t)) for t in rng.integers(-2,3,size=(n,3))]
        perm=[(int(pi[v]),int(pi[u]),neg(t)) for u,v,t in switch(edges,phi)]
        perm=tuple(perm[j] for j in rng.permutation(len(perm)))
        assert ident==graph_invariants(n,perm)
    put("I16","真实图重编号、反向、重排和 switching 不变量","真实周期图",tested=len(val), failures=0)
    pairs=np.asarray([[bool(y[i,1]>.2), lengths[i],len(rows[i]["atoms"])] for i in val])
    put("I17","因果阶段路由与真实标签分布","真实参考序列",phase_tokens=dict(phase_counts),n=len(val),
        corr_bandgap_atoms=spearman(y[val,1],pairs[:,2]),condition_by_phase_grad_trained=False,
        scope="阶段是从 Prefix 得到；同一局部改变是否改善双属性未检验。")
    history="P115_c2_d4_integrated_validation/reports/P115_GO_STOP_Decision.md"
    path=E/history
    table=load(E/"P195_P199_property_conditioned_diffusion/data/P197_MatterGPT_Fair_Comparison_choices.json")
    put("I18","教师候选的真实历史属性资产核验","归档池",source=history,
        archived_report_sha=sha(path),historical_P197_choices_top_level=len(table),generated_dual_reference_labels=0,
        scope="D4/MatterGPT 只读；未用代理选中样本充当真实目标。")
    h32="P32_mrt_graph_dbs/data/mixed_pools.json"
    pools=load(E/h32)
    risk=Counter()
    pool_sizes=Counter()
    for pool in pools:
        q=[int(x["risk"]) for x in pool["items"]]
        assert len(q)>1 and set(q)=={0,1}
        risk.update(q)
        pool_sizes.update([len(q)])
    put("I19","历史训练风险支持重算","混合候选池",source=h32,
         pools=len(pools),label_counts=dict(risk),size_counts=dict(pool_sizes),
         scope="监督来自最终 C2/重建结果，只能检验已探索的 MRT 风险。")
    differences=[]
    rng=np.random.default_rng(225246)
    for _ in range(500):
        legal=rng.choice(9,int(rng.integers(1,10)),replace=False)
        p=np.zeros(9); q=np.zeros(9)
        p[legal]=rng.dirichlet(np.ones(len(legal)))
        q[legal]=rng.dirichlet(np.ones(len(legal)))
        agree=np.minimum(p,q)
        rem=(p-q).clip(min=0)
        if rem.sum():
            mixed=agree+(1-agree.sum())*(rem/rem.sum())
        else:
            mixed=agree
        differences.append(float(np.abs(mixed-p).sum()/2))
        assert np.all(mixed[np.setdiff1d(np.arange(9),legal)]==0)
    histor="P33_exact_speculative_decoding/data/endpoint.json"
    hold=load(E/histor)
    put("I20","枚举接受与回退后分布并读取 P33 实际端点","离散状态",source=histor,
        exact_n=len(differences),max_total_variation=max(differences),historical_endpoint_top_level=list(hold)[:20])
    dump(AUDIT/"twenty_cpu_checks.json",dict(checks=result,seconds=perf_counter()-started,gpu_h=0,threads=2))

def all_head_legal(state,masks,prefix):
    for j,w in enumerate(prefix):
        if w not in ar.rng_vocab or ar.rng_vocab[w] not in masks.allowed_ids(state,WINDOW-j):
            return False
        state.append(w)
    return True

if __name__=="__main__":
    main()
