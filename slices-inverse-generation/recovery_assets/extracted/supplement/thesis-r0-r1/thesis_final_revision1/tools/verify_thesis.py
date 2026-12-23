"""Validate all manuscript exports and scientific-display indexes."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import fitz

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/"evidence"
V=ROOT/"validation"
M=ROOT/"manuscript"
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
MATH="http://schemas.openxmlformats.org/officeDocument/2006/math"


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def off_chart():
    figure = read(E/"Thesis_Figure_Index.csv")
    table = read(E/"Thesis_Table_Index.csv")
    assert len(figure)==6 and len(table)==15
    for rec in figure:
        assert digest(ROOT/rec["pdf"])==rec["pdf_sha256"]
        assert digest(ROOT/rec["data_path"])==rec["data_sha256"]
        name=Path(rec["pdf"]).stem
        assert "verdict: PASS" in (V/f"figure_qa/{name}.collision.log").read_text()
        assert "FAIL" not in (V/f"figure_qa/{name}.text.log").read_text().replace("0 FAIL","")
    for rec in table:
        for rel, check in zip(rec["data_paths"].split("; "),rec["data_hashes"].split("; "),strict=True):
            assert digest(ROOT/rel)==check
    return len(figure),len(table)


def manuscript_sources():
    chapters = sorted((M/"chapters").glob("chapter*.tex"))
    texts = [f.read_text() for f in chapters]
    assert len(texts)==6 and all(len(s)>1300 for s in texts)
    assert all(texts[i].count(r"\begin{algorithm}")==1 for i in (2,3))
    refs=read(E/"Thesis_Reference_Metadata.csv")
    assert len(refs)==len({p["key"] for p in refs})==32
    cites={k.strip() for txt in texts for linked in re.findall(r"\\cite\{([^}]+)\}",txt) for k in linked.split(",")}
    assert cites=={k["key"] for k in refs}
    assert len(re.findall(r"\\bibitem\{",(M/"references.tex").read_text()))==len(refs)
    rechecks=read(E/"Thesis_Independent_Numeric_Recheck.csv")
    assert len(rechecks)==11 and all(float(x["max_abs_difference"])<=1e-10 for x in rechecks)
    quotes=read(E/"Thesis_Claim_Evidence_Matrix.csv")
    for r in quotes:
        refs = [r["report"],*r["source_csv_or_evidence"].split("; "),r["analysis_script"]]
        for rel,check in zip(refs,r["sha256"].split("; "),strict=True):
            assert digest(ROOT.parent/rel)==check,rel
    return len(cites),len(quotes),len(rechecks)


def pdf():
    log=(V/"XeLaTeX_pass3.log").read_text()
    assert not re.search(r"Overfull|Missing character|undefined citations|undefined references|Citation .* undefined|Reference .* undefined",log)
    with fitz.open(ROOT/"pdf/thesis_revision1.pdf") as doc:
        labels=doc.get_toc()
        ptxt="\n".join(p.get_text() for p in doc)
        assert len(doc)>55 and doc.metadata.get("title", "").startswith("面向晶体材料逆向设计")
        files = sorted((M/"chapters").glob("chapter*.tex"))
        expected = {re.search(r"\\chapter\{([^{}]+)\}",p.read_text())[1] for p in files}
        assert len(expected)==6 and expected <= {row[1] for row in labels if row[0]==1}
        text=re.sub(r"\s+","",ptxt)
        for n in ("69.34%","90.01%","20.67","64.58%","89.06%","24.48","7.05%","5.14%",
                  "7.04%","10.93%","51/51","1525/1525","1180/1180","78.47%","91.32%",
                  "70.50","52.92","176","138","[待填]"):
            assert n in text,n
        return len(doc),len(labels)


def word():
    path=ROOT/"word/thesis_revision1.docx"
    with ZipFile(path) as doc:
        assert doc.testzip() is None
        for n in doc.namelist():
            if n.endswith((".xml",".rels")):
                ET.fromstring(doc.read(n))
        root=ET.fromstring(doc.read("word/document.xml"))
        style_paragraphs = root.findall(".//{"+W+"}pStyle")
        assert style_paragraphs
        equations=len(root.findall(".//{"+MATH+"}oMath"))
        embedded=len([x for x in doc.namelist() if x.startswith("word/media/") and x.endswith(".png")])
        return len(root.findall(".//{"+W+"}tbl")),equations,embedded


def main():
    nr,nc,ne=manuscript_sources()
    nf,nt=off_chart()
    pages,bookmarks=pdf()
    wt,wm,wf=word()
    assert wt>=nt and wm>=60 and wf==nf
    report=dict(pages=pages,bookmarks=bookmarks,chapters=6,references=nr,claims=nc,
            recomputed_estimates=ne,numbered_figures=nf,numbered_tables=nt,
            docx_tables=wt,docx_math_elements=wm,docx_embedded_figures=wf,
            missing_glyphs=0,overfull=0,unresolved_references=0)
    (V/"Thesis_Artifact_Verification.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)

if __name__=="__main__":
    main()
