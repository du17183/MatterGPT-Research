"""Prepare an independent R3 tree from the verified R2 distribution after acceptance."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
WAVE=HERE.parent

REFERENCES=(
    dict(key="r3cuda",author="{NVIDIA}",title="CUDA Programming Guide, 4.2 CUDA Graphs",year="2026",
        venue="NVIDIA CUDA Programming Guide",kind="online",
        url="https://docs.nvidia.com/cuda/cuda-programming-guide/04-special-topics/cuda-graphs.html",
        formatted="NVIDIA. CUDA Programming Guide. 4.2 CUDA Graphs[EB/OL]. [2026-12-11].",link_text="CUDA Graphs"),
    dict(key="r3clock",author="Gujarati, Arpan and Karimi, Reza and Alzayat, Safya and others",
        title="Serving DNNs like Clockwork: Performance Predictability from the Bottom Up",year="2020",
        venue="OSDI",kind="inproceedings",pages="443--462",
        url="https://www.usenix.org/conference/osdi20/presentation/gujarati",
        formatted="GUJARATI A, KARIMI R, ALZAYAT S, et al. Serving DNNs like Clockwork: Performance Predictability from the Bottom Up[C]//OSDI. 2020: 443--462.",link_text="OSDI 2020"),
    dict(key="r3mitosis",author="Wei, Xingda and Lu, Fangming and Wang, Tianxia and others",
        title="No Provisioned Concurrency: Fast RDMA-codesigned Remote Fork for Serverless Computing",year="2023",
        venue="OSDI",kind="inproceedings",
        url="https://www.usenix.org/conference/osdi23/presentation/wei-rdma",
        formatted="WEI X, LU F, WANG T, et al. No Provisioned Concurrency: Fast RDMA-codesigned Remote Fork for Serverless Computing[C]//OSDI. 2023.",link_text="OSDI 2023"),
    dict(key="r3jarvis",author="Choudhary, Kamal and Garrity, Kevin F. and Reid, Andrew C. E. and others",
        title="The joint automated repository for various integrated simulations (JARVIS) for data-driven materials design",
        year="2020",venue="npj Computational Materials",kind="article",pages="173",
        url="https://www.nature.com/articles/s41524-020-00440-1",doi="10.1038/s41524-020-00440-1",
        formatted="CHOUDHARY K, GARRITY K F, REID A C E, et al. The joint automated repository for various integrated simulations (JARVIS) for data-driven materials design[J]. npj Computational Materials, 2020, 6: 173.",link_text="DOI: 10.1038/s41524-020-00440-1"),
    dict(key="r3shapley",author="Shapley, Lloyd S.",title="A Value for n-Person Games",year="1953",
        venue="Contributions to the Theory of Games, Volume II",kind="incollection",pages="307--318",
        url="https://doi.org/10.1515/9781400881970-018",doi="10.1515/9781400881970-018",
        formatted="SHAPLEY L S. A Value for n-Person Games[M]//KUHN H W, TUCKER A W. Contributions to the Theory of Games. Princeton University Press, 1953, II: 307--318.",link_text="DOI: 10.1515/9781400881970-018")
)


def acceptance():
    for confirm, ablate in (("cost", "cost-ablation"), ("refined", "ablation")):
        files = [WAVE/"raw"/f"{name}-audit.json" for name in (confirm, ablate)]
        if all(path.is_file() and json.loads(path.read_bytes())["passes"] for path in files):
            return confirm, ablate
    raise RuntimeError("R3 requires passing independent confirmation and exact factorial ablation")


def verified_original(r2):
    manifest=r2/"RELEASE_SHA256SUMS"
    for line in manifest.read_text().splitlines():
        expected,name=line.split(maxsplit=1)
        actual=sha256((r2/name.strip()).read_bytes()).hexdigest()
        if actual!=expected:
            raise RuntimeError(f"Archived R2 does not match its release hash: {name}")
    return manifest


def add_bibliography(root):
    metadata=root/"evidence/Thesis_Reference_Metadata.csv"
    with metadata.open() as file:
        reader=csv.DictReader(file)
        existing=list(reader)
        headers=reader.fieldnames
    index=max(int(r["index"]) for r in existing)
    refs=[]
    bibtex=[]
    for i,ref in enumerate(REFERENCES,index+1):
        existing.append(dict(ref,index=i,review_date="2026-12-11",checked_at=ref["url"]))
        refs.append(r"\bibitem{"+ref["key"]+"}\n"+ref["formatted"]+
                    r" \href{"+ref["url"]+"}{"+ref["link_text"]+"}.\n")
        venue="booktitle" if ref["kind"] in ("inproceedings","incollection") else ("journal" if ref["kind"]=="article" else "howpublished")
        fields=dict(title=ref["title"],author=ref["author"],year=ref["year"],url=ref["url"])
        fields[venue]=ref["venue"]
        if ref.get("doi"):
            fields["doi"]=ref["doi"]
        if ref.get("pages"):
            fields["pages"]=ref["pages"]
        bibtex.append("@"+("misc" if ref["kind"]=="online" else ref["kind"])+"{"+ref["key"]+",\n"+
                 ",\n".join(f"  {k} = {{{v}}}" for k,v in fields.items())+"\n}\n")
    with metadata.open("w",newline="") as file:
        out=csv.DictWriter(file,fieldnames=headers)
        out.writeheader(); out.writerows(existing)
    path=root/"manuscript/references.tex"
    path.write_text(path.read_text().replace(r"\end{thebibliography}",
        "".join(refs)+r"\end{thebibliography}",1))
    with (root/"manuscript/references.bib").open("a") as f:
        f.write("\n"+"\n".join(bibtex))


def prepare(r2,root):
    experiment,audit=acceptance()
    manifest=verified_original(r2)
    root.mkdir(parents=True,exist_ok=False)
    prefix="thesis_final_revision2/"
    with ZipFile(r2/"thesis_revision2_complete.zip") as src:
        for member in src.namelist():
            relative=Path(member.removeprefix(prefix))
            if not member.startswith(prefix) or not relative.parts or ".." in relative.parts or relative.is_absolute():
                continue
            if (relative.parts[0] not in ("manuscript","evidence") and
                relative.as_posix() not in ("tools/build_pdf.sh","tools/build_word.py")):
                continue
            out=root/relative
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(src.read(member))
    c2=root/"manuscript/chapters/chapter3_c2.tex"
    original_record=dict(accepted_confirmation=experiment, accepted_ablation=audit, release_manifest=manifest.read_text(),chapter3_c2_sha256=sha256(c2.read_bytes()).hexdigest())
    (root/"evidence/R2_provenance.json").write_text(json.dumps(original_record,indent=2)+"\n")
    (root/"word").mkdir()
    for src,dst,heading in (
        ("chapter4_b3.tex","b3_kernel.tex","统一重构内核 B3 的合同与历史验证"),
        ("chapter5_system_experiments.tex","r2_system.tex","历史系统集成与固定资源重放")):
        path=root/"manuscript/chapters"/src
        target=root/"manuscript/appendices"/dst
        _,body=path.read_text().split("\n",1)
        opening=(r"\chapter{"+heading+"}\n")
        body=body.replace("晶体逆向设计系统及两个核心算法的接入位置","历史流水线的 C2 与 B3 接入位置").replace(
            "Crystal inverse design pipeline and integration points of the two core algorithms",
            "C2 and B3 integration in the historical pipeline")
        target.write_text(opening+body)
        path.unlink()
    main=root/"manuscript/main.tex"
    text=(main.read_text().replace(r"\input{chapters/chapter4_b3}",r"\input{chapters/chapter4_online}").replace(
          r"\input{chapters/chapter5_system_experiments}",r"\input{chapters/chapter5_r3_experiments}").replace(
          r"\input{appendices/extra_results}",r"\input{appendices/extra_results}"+"\n"+
          r"\input{appendices/b3_kernel}"+"\n"+r"\input{appendices/r2_system}").replace(
          r"\begin{document}",r"\input{tables/r3_macros}"+"\n"+r"\begin{document}"))
    main.write_text(text)
    pdf=root/"tools/build_pdf.sh"
    pdf.write_text(pdf.read_text().replace("thesis_revision2","thesis_revision3"))
    word=root/"tools/build_word.py"
    text=word.read_text()
    text=text.replace('import csv\n','import csv\nimport json\nimport os\n',1)
    text=text.replace('("B","appendices/extra_results.tex")):', '("B","appendices/extra_results.tex"), ("C","appendices/b3_kernel.tex"), ("D","appendices/r2_system.tex")):')
    text=text.replace('txt=read(path)\n        txt=re.sub', 'txt=expand(read(path))\n        txt=re.sub')
    text=text.replace('for k in ("figure","table"):', 'for k in ("figure","table"):')
    text=text.replace('return "\\n".join([r"""\\documentclass{article}', 'reading="\\n".join([r"""\\documentclass{article}')
    boundary='\\end{document}"""])\n\n\ndef apply_word_style'
    new=(
      '\\end{document}"""])\n'
      '    macros=json.loads((ROOT/"evidence/r3/manuscript-values.json").read_text())\n'
      '    return re.sub(r"\\\\(Rthree[A-Za-z]+)(?:\\{\\})?",lambda m:macros[m[1]],reading)\n\n\n'
      'def apply_word_style')
    assert boundary in text
    text=text.replace(boundary,new)
    text=text.replace('}inline"))==6','}inline"))==9')
    text=text.replace('"51/51","70.50","参考文献","致谢"', '"51/51","70.50","异构流水线","参考文献","致谢"')
    text=text.replace('if datadir: cmd.insert(1,"--data-dir="+datadir)',
         'if datadir: cmd.insert(1,"--data-dir="+datadir)\n'
         '        if os.environ.get("R3_REFERENCE_DOCX"):\n'
         '            cmd.insert(1,"--reference-doc="+os.environ["R3_REFERENCE_DOCX"])')
    word.write_text(text.replace("thesis_revision2","thesis_revision3"))
    add_bibliography(root)
    assert c2.is_file() and sha256(c2.read_bytes()).hexdigest()==original_record["chapter3_c2_sha256"]


if __name__=="__main__":
    prepare(*(Path(p).resolve() for p in sys.argv[1:]))
