"""Verify printed figure labels, clickable references and the Word parameter tables."""
import csv
import json
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile
import xml.etree.ElementTree as ET

import fitz

ROOT = Path(__file__).resolve().parents[1]
FIGURES = {
    "3-1": ("冻结解码器", "合法Token掩码", "配对采样", "状态转移", "更新后的拓扑状态与剩余Token预算"),
    "4-1": ("有界差分模板", "原始变量索引", "预留物理评价预算", "保序FP64扰动行", "按索引回填与提交", "完整目标值与梯度"),
    "5-1": ("冻结MatterGPT", "C2动态周期拓扑", "B3保序FP64", "批量有限差分", "SLICES",
            "D01根路径复用", "ALIGNN代理属性", "D4质量过滤", "MaxMin选择"),
}

def normalize(s):
    return re.sub(r"\s+", "", s)

def rows(path):
    with (ROOT/path).open(newline="") as stream:
        return list(csv.DictReader(stream))

def main(extractor):
    pdf = ROOT/"pdf/thesis_revision2.pdf"
    poppler = subprocess.run([extractor, "-layout", str(pdf), "-"], capture_output=True, text=True, check=True)
    assert not poppler.stderr.strip(),poppler.stderr
    assert "\ufffd" not in poppler.stdout
    refs = rows("evidence/R2_Reference_Audit.csv")
    figures=[]
    with fitz.open(pdf) as doc:
        pages=[p.get_text() for p in doc]
        links={ln.get("uri","") for p in doc for ln in p.get_links()}
        missing=[r["url"] for r in refs if r["url"] not in links]
        assert not missing, missing
        lines=normalize(poppler.stdout)
        assert "17464–17497" in lines or "17464-17497" in lines
        text_lines=[normalize(line) for page in pages for line in page.splitlines()]
        for r in refs:
            if r["doi"]:
                assert any(r["doi"] in line for line in text_lines),r["doi"]
        for row in rows("validation/page_review/figure_physical_pages.csv"):
            number=row["number"]
            if number not in FIGURES:
                continue
            p=int(row["pdf_page"])
            t=normalize(pages[p-1])
            absent=[k for k in FIGURES[number] if k not in t]
            assert not absent,(number,absent)
            figures.append(dict(figure=number,pdf_page=p,verified_fragment_count=len(FIGURES[number])))
        headings={x[1] for x in doc.get_toc()}
        assert "独创性声明" in headings and "独创性说明" not in headings
        legacy_math=[i+1 for i,t in enumerate(pages) if "\ufffd" in t]
    with ZipFile(ROOT/"word/thesis_revision2.docx") as z:
        node=ET.fromstring(z.read("word/document.xml"))
        w="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        t=normalize("".join(n.text or "" for tbl in node.iter(w+"tbl") for n in tbl.iter(w+"t")))
        anchors=("冻结来源","几何含义","独立度量对角项数","成键项排斥系数","完整FG请求","OAM-S","OAM-L","合理唯一CIF/min")
        assert all(a in t for a in anchors),[a for a in anchors if a not in t]
    print(json.dumps(dict(figures=figures,citation_urls=len(refs),single_line_dois=sum(bool(r["doi"]) for r in refs),
                          poppler_replacement_characters=0,legacy_mupdf_math_pages=legacy_math,
                          word_table_anchors=len(anchors)),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main(sys.argv[1])
