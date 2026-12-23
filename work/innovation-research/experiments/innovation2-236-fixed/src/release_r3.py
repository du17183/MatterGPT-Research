"""Publish only verified final artifacts, with the original R2 checksum and C2 chapter intact."""
from hashlib import sha256
import json
from pathlib import Path
from shutil import copy2
import sys
from zipfile import ZIP_DEFLATED, ZipFile

EXP=Path(__file__).resolve().parents[1]
WORKSPACE=EXP.parents[3]
PREFIX="thesis_final_revision3"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def release(build,dest):
    audit=json.loads((EXP/"raw/independent-audit.json").read_bytes())
    assert audit["passes"] and audit["complete"] and len(audit["blocks"])==6
    r2=WORKSPACE/"outputs/thesis-r2"
    for line in (r2/"RELEASE_SHA256SUMS").read_text().splitlines():
        expected,name=line.split(maxsplit=1)
        assert digest(r2/name.strip())==expected,name
    with ZipFile(r2/"thesis_revision2_complete.zip") as old:
        expected=old.read("thesis_final_revision2/manuscript/chapters/chapter3_c2.tex")
    assert (build/"manuscript/chapters/chapter3_c2.tex").read_bytes()==expected
    pdf=build/"pdf/thesis_revision3.pdf"
    doc=build/"word/thesis_revision3.docx"
    assert pdf.read_bytes().startswith(b"%PDF-")
    with ZipFile(doc) as word:
        assert word.testzip() is None
        assert "word/document.xml" in word.namelist()
    verification=build/"validation/R3_delivery_verification.json"
    assert verification.is_file() and json.loads(verification.read_bytes())["pass"]
    dest.mkdir(parents=True,exist_ok=False)
    for source in (pdf,doc):
        copy2(source,dest/source.name)
    files=[x for d in ("manuscript","evidence","pdf","word","tools","validation")
           for x in (build/d).rglob("*") if x.is_file() and "__pycache__" not in x.parts]
    files.extend(x for x in build.glob("*.md") if x.is_file())
    paths=[x for x in files if x.relative_to(build).parts[0] in ("manuscript","tools") or x.name=="README.md"]
    for short,selected in (("latex",paths),("complete",files)):
        output=dest/f"thesis_revision3_{short}.zip"
        with ZipFile(output,"w",ZIP_DEFLATED) as bundle:
            for path in sorted(selected):
                bundle.write(path,f"{PREFIX}/{path.relative_to(build).as_posix()}")
        with ZipFile(output) as bundle:
            assert bundle.testzip() is None
            assert bundle.read(f"{PREFIX}/manuscript/chapters/chapter3_c2.tex")==expected
    sums="".join(f"{digest(p)}  {p.name}\n" for p in sorted(dest.iterdir()))
    (dest/"RELEASE_SHA256SUMS").write_text(sums)


if __name__=="__main__":
    release(*(Path(p).resolve() for p in sys.argv[1:]))
