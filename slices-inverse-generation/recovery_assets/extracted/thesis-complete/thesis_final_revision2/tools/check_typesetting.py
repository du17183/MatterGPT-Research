"""Render every PDF page for contact-sheet review and check the delivery structure."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import fitz
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "audit"
QA = ROOT / "validation" / "page_review"
QA.mkdir(parents=True, exist_ok=True)
MASTER = ROOT.parent / "thesis_final"
PDF = ROOT / "pdf" / "thesis_revision2.pdf"
WORD = ROOT / "word" / "thesis_revision2.docx"
MATH = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def page_img(page, scale):
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
    return Image.frombytes("RGB", [pix.width, pix.height], pix.samples)


def sheet(pages, dest, scale=.24, columns=5, label_height=17):
    frames = [(page.number + 1, page_img(page, scale)) for page in pages]
    width = max(im.width for _, im in frames) + 12
    height = max(im.height for _, im in frames) + label_height + 8
    canvas = Image.new("RGB", (width * columns, height * ((len(frames) + columns - 1) // columns)), "#d5dce2")
    for n, (page_num, im) in enumerate(frames):
        left, top = n % columns * width, n // columns * height
        canvas.paste(im, (left + 6, top + label_height))
        ImageDraw.Draw(canvas).text((left + 6, top + 1), f"PDF {page_num}", fill="black")
    canvas.save(dest)


def read_csv(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


with fitz.open(PDF) as doc, fitz.open(MASTER / "pdf" / "thesis_draft.pdf") as original:
    n = len(doc)
    assert len(original) == 81
    toc = doc.get_toc()
    chapter_titles = [
        re.search(r"\\chapter\{([^{}]+)\}", f.read_text())[1]
        for f in sorted((ROOT / "manuscript" / "chapters").glob("chapter*.tex"))
    ]
    assert len(chapter_titles) == 6
    assert all(title in {line[1] for line in toc} for title in chapter_titles)
    assert len({(row[0], row[1], row[2]) for row in toc}) == len(toc)
    page_text = [page.get_text() for page in doc]
    blank = [i + 1 for i, value in enumerate(page_text) if not value.strip()]
    assert all(i % 2 == 0 for i in blank), blank
    joined = re.sub(r"\s+", "", "".join(page_text))
    anchor = ( "69.34%", "90.01%", "20.67", "64.58%", "89.06%", "24.48", "7.05%", "5.14%", "8.48%", "6.82%",
               "8.80%", "5.81%", "51/51", "1525/1525", "1180/1180", "78.47%", "91.32%",
               "70.50", "52.92", "176", "138", "53.03%", "6.23%", "3.59%", "174", "独创性声明", "学位论文数据集", "缩略语表", "符号说明")
    for key in anchor:
        assert key in joined, key
    english_pages = [i + 1 for i, value in enumerate(page_text) if "Crystal inverse design requires" in value]
    keywords_page = [i + 1 for i, value in enumerate(page_text) if "inverse design of crystalline materials;" in value]
    assert len(english_pages) == 1 and keywords_page == english_pages, (english_pages, keywords_page)
    table_titles = read_csv(ROOT / "evidence" / "R2_Table_Index.csv")
    for title in table_titles:
        caption = re.sub(r"\s+", "", "表" + title["number"] + title["title_zh"])
        matches = [i + 1 for i, value in enumerate(page_text) if caption in re.sub(r"[\s:：]+", "", value)]
        assert matches, title
        title["pdf_page"] = matches[-1]
    with (QA / "table_physical_pages.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("number", "table", "page", "pdf_page"))
        writer.writeheader()
        writer.writerows({key: row[key] for key in writer.fieldnames} for row in table_titles)
    for start in range(0, n, 25):
        sheet([doc[i] for i in range(start, min(n, start + 25))], QA / f"pages_{start+1:02d}_{min(n,start+25):02d}.jpg")
    requested = {"3-2", "3-3", "4-1a", "4-1b", "4-1c", "4-1a", "4-1b", "4-1c", "4-3a", "4-3b", "5-2a", "5-2b", "5-3"}
    for row in table_titles:
        if row["number"] in requested:
            index = row["pdf_page"] - 1
            page_img(doc[index], .95).save(QA / f"table_{row['number']}_pdf{index+1}.png")
    sheet([original[i - 1] for i in (40, 41, 49, 56)], QA / "original_requested_pages.jpg", scale=.42, columns=4)
    figure_titles = read_csv(ROOT / "evidence" / "R2_Figure_Index.csv")
    figure_locations = []
    for row in figure_titles:
        target = re.sub(r"\s+", "", "图" + row["number"] + row["title_zh"])
        pages = [i + 1 for i, value in enumerate(page_text) if target in re.sub(r"[\s:：]+", "", value)]
        assert pages, target
        item = {k: row[k] for k in ("number", "figure", "page")}
        item["pdf_page"] = pages[-1]
        figure_locations.append(item)
        if row["number"] in {"3-1", "4-1", "5-1"}:
            page_img(doc[pages[-1] - 1], 1.35).save(QA / f"figure_{row['number']}_pdf{pages[-1]}.png")
    with (QA / "figure_physical_pages.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("number", "figure", "page", "pdf_page"))
        writer.writeheader()
        writer.writerows(figure_locations)
    for label, keys in {
        "abbreviations": ("缩略语表", "OAM-S", "OAM-L", "CDVAE", "DiffCSP"),
        "cn_abstract": ("晶体逆向设计需要", "52.92"),
        "en_abstract": ("Crystal inverse design requires", "52.92"),
        "declaration": ("独创性声明", "本人声明"),
        "dataset": ("学位论文数据集", "论文题目与文种见封面"),
    }.items():
        pages = [i for i, value in enumerate(page_text) if all(key in value for key in keys)]
        assert len(pages) == 1, (label, pages)
        page_img(doc[pages[0]], 1.1).save(QA / f"{label}_pdf{pages[0] + 1}.png")
    for num in (1,3,5,7,11,13,15,21,45,46,55,56,57,58,59,65,66,67,69,71,73):
        if num <= n:
            page_img(doc[num-1], .95).save(QA / f"selected_pdf{num:02d}.png")
    report = {
        "original_pages": len(original), "revision_pages": n, "chapter_count": 6, "bookmarks": len(toc),
        "template_blank_pages": blank, "english_abstract_pdf_pages": english_pages,
        "numbered_tables": len(table_titles), "numbered_figures": 6,
    }
log = (ROOT / "validation" / "XeLaTeX_pass3.log").read_text()
assert not re.search(r"Overfull|Missing character|undefined citations|undefined references|Citation .* undefined|Reference .* undefined", log)
assert len(read_csv(ROOT / "evidence" / "Thesis_Reference_Metadata.csv")) == 32
assert len(read_csv(ROOT / "evidence" / "Thesis_Claim_Evidence_Matrix.csv")) == 24
assert len(read_csv(ROOT / "evidence" / "R2_Table_Index.csv")) == 16
assert len(read_csv(ROOT / "evidence" / "R2_Figure_Index.csv")) == 6
for record in read_csv(ROOT / "evidence" / "R2_Figure_Index.csv"):
    assert digest(ROOT / record["pdf"]) == record["pdf_sha256"]
    assert digest(ROOT / record["data_path"]) == record["data_sha256"]
    name = Path(record["pdf"]).stem
    assert "verdict: PASS" in (ROOT / "validation" / "figure_qa" / (name + ".collision.log")).read_text()
    assert "verdict: PASS" in (ROOT / "validation" / "figure_qa" / (name + ".text.log")).read_text()
with ZipFile(WORD) as package:
    assert package.testzip() is None
    for filename in package.namelist():
        if filename.endswith((".xml", ".rels")):
            ET.fromstring(package.read(filename))
    docx = ET.fromstring(package.read("word/document.xml"))
    report["word_tables"] = len(docx.findall(".//{" + W + "}tbl"))
    report["word_equations"] = len(docx.findall(".//{" + MATH + "}oMath"))
    report["word_figures"] = sum(filename.startswith("word/media/") for filename in package.namelist())
    assert report["word_tables"] >= 15 and report["word_equations"] >= 60 and report["word_figures"] == 6
    text = "".join(t.text or "" for t in docx.iter("{" + W + "}t"))
    for term in ("独创性声明", "学位论文使用授权", "学位论文数据集", "4-1a", "4-1b", "4-1c", "4-3a", "4-3b", "5-2a", "5-2b", "目标臂 GPU 推理耗时/s"):
        assert term in text, term
    assert "来源链接" not in text
report["references"] = 32
report["line_overflows"] = 0
report["missing_glyphs"] = 0
report["unresolved_refs"] = 0
(AUDIT / "Typesetting_Summary.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
print(json.dumps(report, ensure_ascii=False))
