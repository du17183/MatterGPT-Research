"""Refresh the R2 evidence index using frozen sources only."""
from collections import Counter
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E = ROOT/"evidence"
P = ROOT.parent
P442 = P/"experiments/P438_P442_b3_execution_optimization"

def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))

def write(path, items, fields=None):
    with path.open("w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=fields or list(items[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(items)

def identity(path):
    return sha256(path.read_bytes()).hexdigest()

def rel(path):
    return str(path.relative_to(P))

def claims():
    original = P/"thesis_final_revision1/evidence/Thesis_Claim_Evidence_Matrix.csv"
    items=rows(original)
    report = P442/"P442_GO_STOP_Decision.md"
    effect = P442/"P442_Paired_Effects.csv"
    trajectory = P442/"P442_Solver_Trajectory_Results.csv"
    runtime = P442/"P442_independent_confirmation/P442_Full_P96_Runtime.csv"
    parallel = P442/"P442_independent_confirmation/P442_Throughput_Results.csv"
    decision = P442/"src/analyze442.py"
    if not decision.is_file():
        decision = P442/"P442_Thesis_Recommendation.md"
    t=rows(trajectory)
    assert len(t)==174 and all(r["exact"]=="True" and r["trajectory_bitwise"]=="True" for r in t)
    out=[r for r in rows(effect) if r["phase"]=="P441" and r["arm"]=="strict_workspace"]
    assert len(out)>=3
    ptable=rows(parallel)
    assert all(int(r["requests"])==int(r["valid_cifs"])==8 and r["slot_budget"]=="4" for r in ptable)
    snapshot=P442/"raw/P438"
    names=sorted(snapshot.glob("**/context_*.json.gz"))
    frozen=Counter()
    for name in names:
        with gzip.open(name,"rt") as stream:
            a=json.load(stream)["args"]
        frozen[(a[13],a[14],a[17],a[18])]+=1
    assert len(names)==12 and frozen=={(0.,0.01,0.5,True):12}
    (ROOT/"validation/R2_Archived_Parameter_Check.json").write_text(json.dumps({
        "files":[{"path":rel(p),"sha256":identity(p)} for p in names],
        "archive":"P438 Stage 2 frozen B3 argument snapshots",
        "records":12,"k_b":0.0,"k_u":0.01,"angle_weight":0.5,"repul":True,
        "forwards_or_objective_calls":0,
    },indent=2)+"\n")
    def add(cid,section,claim,refs,units,stat,ci,denominator):
        items.append(dict(claim_id=cid,section=section,claim=claim,experiment="P438–P442",
            report=rel(report), source_csv_or_evidence="; ".join(map(rel,refs)),
            analysis_script=rel(decision),sample_units=units,statistic=stat,confidence_interval=ci,
            sha256="; ".join(map(identity,[report,*refs,decision])),
            public_status="本地封存确认；公开覆盖范围本轮未核查",
            reproducibility_scope="历史 CPU 开发证据；正式默认 B3 源自 P406",
            denominator=denominator))
    add("S10","4.12.1,5.8","严格度量复用加工作区：Native Stage 2 53.03%；完整 P96 Native 6.23%、Hard 3.59%；174/174 可比较配对通过",
        [effect,trajectory,runtime],"8 组成/协议；一致性合并 174 对","冻结的配对总时长比较",
        "Stage 2 [48.93%,58.93%]；Native [3.12%,9.94%]；Hard [−7.95%,9.74%]",
        "局部和整程分别计时；240 次完整调用为跨阶段规模，174 为配对一致性分母")
    add("S11","5.8","四核跨晶体 B3 33.8–35.9 CIF/min；晶体内 9.8–12.5 CIF/min；BLAS4 全流程段错误归档",
        [parallel,P442/"P440_parallel_perturbation_execution/P440_Thread_Safety_Audit.md"],
        "每方案两批、每批 8 次请求","各重复最小至最大；未报告 CI","未报告",
        "成功写出的 CIF/批次实测分钟；每批 8/8 写出；仅 BLAS1 均衡组")
    write(E/"Thesis_Claim_Evidence_Matrix.csv",items)

def bibliography():
    original={r["key"]:r for r in rows(P/"thesis_final_revision1/audit/Reference_Audit.csv")}
    current=rows(E/"Thesis_Reference_Metadata.csv")
    notes={
        "diffcsp":("https://www.proceedings.com/content/075/075280-0767open.pdf",
                   "本轮查出版社标页 PDF 首末页，加入 17464–17497；NeurIPS 官方 DOI 保留"),
        "transformer":("https://proceedings.neurips.cc/paper_files/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html",
                       "正式卷 30，保留既有会议录页码 5998–6008，去除中英文混合的链接尾注"),
        "xgrammar":("https://proceedings.mlsys.org/paper_files/paper/2025/file/5c20ca4b0b20b0bd2f1d839dc605e70f-Paper-Conference.pdf",
                    "采用正式 PDF 的完整作者及顺序；摘要页作者列表有出入；卷 7；未加入未定位的总卷页码及 DOI"),
        "archive":("https://api.github.com/repos/du17183/slices-inverse-generation/git/ref/tags/new-server-rebuild-20261210-v2",
                   "认证只读 API 解析至 2d6997998dbd9abfc72d74a716874d48c7a516f9；可点击目标为固定标签"),
    }
    out=[]
    missing=[]
    for v in current:
        k=v["key"]
        old=original[k]
        evidence,reason=notes.get(k,(old["metadata_evidence_url"],old["remark"]))
        verified="本轮重核；" if k in notes else "沿用同日 R1 官方或替代证据复核；"
        out.append(dict(index=v["index"],key=k,type=v["kind"],authors=v["author"],title=v["title"],year=v["year"],
                        venue=v["venue"],volume=v["volume"],issue=v["number"],pages=v["pages"],article=v["article"],
                        doi=v["doi"],url=v["url"],evidence_url=evidence,access_date=old["access_date"],
                        source_status=verified+old["access_result"],revision_note=reason))
    for k,field,reason in (
        ("xgrammar","总卷页码、DOI","会议落地页与正式 PDF 未提供可认证的卷内页码或 DOI。"),
        ("transformer","会议版本 DOI","NeurIPS 官方条目未提供 DOI，引用保留会议原页。"),
        ("cdvae","会议 DOI、总卷页码","OpenReview 链接在审核工具访问受限，以 arXiv 与原有 ICLR 元数据核对。"),
        ("nucleus","会议 DOI、总卷页码","OpenReview 链接在审核工具访问受限，以 arXiv 与原有 ICLR 元数据核对。"),
        ("alexandria","发布年份","项目官方数据页未给单一出版年，使用在线访问日期。"),
    ):
        r=next(x for x in out if x["key"]==k)
        missing.append(dict(index=r["index"],key=k,field=field,status="未核实，保留可核对的著录",reason=reason,evidence_url=r["evidence_url"]))
    write(E/"R2_Reference_Audit.csv",out)
    write(E/"R2_Reference_Unverified.csv",missing)

if __name__=="__main__":
    claims()
    bibliography()
