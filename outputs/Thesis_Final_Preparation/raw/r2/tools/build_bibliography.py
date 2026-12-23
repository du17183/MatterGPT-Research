"""Create editable BibTeX and the template's numeric citation block."""
import csv
from html import unescape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MAN = ROOT/"manuscript"
EVID = ROOT/"evidence"
DATE = "2026-12-10"
CR = json.loads((EVID/"Thesis_Crossref_Records.json").read_text())

def rec(author, title, year, venue, url, doi="", volume="", number="", pages="", article="", kind="article",
        arxiv="", publisher="", checked_at=""):
    return locals()

def cross(key, article="", kind="article", venue="", short_title="", extra_pages=""):
    row=CR[key]
    assert not row.get("error"),key
    authors = [r.get("family",r.get("name","")) + (", "+r["given"] if r.get("given") else "") for r in row.get("author",[])]
    doi=row["DOI"]
    return rec(" and ".join(authors),short_title or row["title"][0],str(row["published"]["date-parts"][0][0]),
               venue or (row.get("container-title") or [""])[0],f"https://doi.org/{doi}",doi,
               row.get("volume",""),row.get("issue",""),extra_pages or row.get("page",""),
               article or row.get("article-number",""),kind,publisher=row.get("publisher",""),checked_at=row["endpoint"])

records={
    "mp":rec("Jain, Anubhav and Ong, Shyue Ping and Hautier, Geoffroy and others",
             "Commentary: The Materials Project: A materials genome approach to accelerating materials innovation",
             "2013","APL Materials","https://doi.org/10.1063/1.4812323","10.1063/1.4812323","1","1",article="011002",
             checked_at="https://web.mit.edu/ceder/publications/2013_Jain_Materials_Project.pdf"),
    "gnome":rec("Merchant, Amil and Batzner, Simon and Schoenholz, Samuel S. and Aykol, Muratahan and Cheon, Gowoon and Cubuk, Ekin Dogus",
                "Scaling deep learning for materials discovery","2023","Nature","https://www.nature.com/articles/s41586-023-06735-9",
                "10.1038/s41586-023-06735-9","624",pages="80--85"),
    "slices":rec("Xiao, Hang and Li, Rong and Shi, Xiaoyang and Chen, Yan and Zhu, Liangliang and Chen, Xi and Wang, Lei",
                 "An invertible, invariant crystal representation for inverse design of solid-state materials using generative deep learning",
                 "2023","Nature Communications","https://www.nature.com/articles/s41467-023-42870-7","10.1038/s41467-023-42870-7",
                 "14","1",article="7027",checked_at="https://pubmed.ncbi.nlm.nih.gov/37919277/"),
    "mattergpt":rec("Chen, Yan and Wang, Xueru and Deng, Xiaobin and Liu, Yilun and Chen, Xi and Zhang, Yunwei and Wang, Lei and Xiao, Hang",
                "MatterGPT: A Generative Transformer for Multi-Property Inverse Design of Solid-State Materials","2024",
                "arXiv 预印本","https://arxiv.org/abs/2408.07608v1","10.48550/arXiv.2408.07608",kind="preprint",arxiv="2408.07608v1"),
    "cdvae":rec("Xie, Tian and Fu, Xiang and Ganea, Octavian-Eugen and Barzilay, Regina and Jaakkola, Tommi",
                "Crystal Diffusion Variational Autoencoder for Periodic Material Generation","2022","International Conference on Learning Representations",
                "https://arxiv.org/abs/2110.06197",kind="inproceedings",arxiv="2110.06197",
                checked_at="https://openreview.net/forum?id=03RLpj-tc_"),
    "diffcsp":rec("Jiao, Rui and Huang, Wenbing and Lin, Peijia and Han, Jiaqi and Chen, Pin and Lu, Yutong and Liu, Yang",
                  "Crystal Structure Prediction by Joint Equivariant Diffusion","2023","Advances in Neural Information Processing Systems",
                  "https://proceedings.neurips.cc/paper_files/paper/2023/hash/38b787fc530d0b31825827e2cc306656-Abstract-Conference.html",
                  "10.52202/075280-0767","36",pages="17464--17497",kind="inproceedings",arxiv="2309.04475",
                  checked_at="https://www.proceedings.com/content/075/075280-0767open.pdf"),
    "mattergen":rec("Zeni, Claudio and Pinsler, Robert and Zügner, Daniel and others",
                    "A generative model for inorganic materials design","2025","Nature",
                    "https://www.nature.com/articles/s41586-025-08628-5","10.1038/s41586-025-08628-5","639",pages="624--632"),
    "crystallm":rec("Antunes, Luis M. and Butler, Keith T. and Grau-Crespo, Ricardo",
                    "Crystal structure generation with autoregressive large language modeling","2024","Nature Communications",
                    "https://www.nature.com/articles/s41467-024-54639-7","10.1038/s41467-024-54639-7","15",article="10570"),
    "cif":cross("cif"),
    "eon":rec("Eon, Jean Guillaume","Topological features in crystal structures: a quotient graph assisted analysis of underlying nets and their embeddings",
              "2016","Acta Crystallographica Section A: Foundations and Advances","https://pubmed.ncbi.nlm.nih.gov/27126104/",
              "10.1107/S2053273315022950","72","3","268--293"),
    "transformer":rec("Vaswani, Ashish and Shazeer, Noam and Parmar, Niki and Uszkoreit, Jakob and Jones, Llion and Gomez, Aidan N. and Kaiser, Łukasz and Polosukhin, Illia",
       "Attention Is All You Need","2017","Advances in Neural Information Processing Systems",
       "https://proceedings.neurips.cc/paper_files/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html",
       volume="30",pages="5998--6008",kind="inproceedings",arxiv="1706.03762"),
    "gcd":cross("gcd",kind="inproceedings"),
    "picard":cross("picard",kind="inproceedings"),
    "xgrammar":rec("Dong, Yixin and Ruan, Charlie F. and Cai, Yaxing and Lai, Ruihang and Xu, Ziyi and Zhao, Yilong and Chen, Tianqi",
         "XGrammar: Flexible and Efficient Structured Generation Engine for Large Language Models","2025",
         "Proceedings of Machine Learning and Systems","https://proceedings.mlsys.org/paper_files/paper/2025/hash/5c20ca4b0b20b0bd2f1d839dc605e70f-Abstract-Conference.html",
         volume="7",kind="inproceedings",arxiv="2411.15100"),
    "mtp":rec("Gloeckle, Fabian and Youbi Idrissi, Badr and Rozière, Baptiste and Lopez-Paz, David and Synnaeve, Gabriel",
              "Better & Faster Large Language Models via Multi-token Prediction","2024","Proceedings of the 41st International Conference on Machine Learning",
              "https://proceedings.mlr.press/v235/gloeckle24a.html",volume="235",pages="15706--15734",kind="inproceedings"),
    "specdec":rec("Leviathan, Yaniv and Kalman, Matan and Matias, Yossi","Fast Inference from Transformers via Speculative Decoding",
          "2023","Proceedings of the 40th International Conference on Machine Learning","https://proceedings.mlr.press/v202/leviathan23a.html",
          volume="202",pages="19274--19286",kind="inproceedings",arxiv="2211.17192"),
    "nucleus":rec("Holtzman, Ari and Buys, Jan and Du, Li and Forbes, Maxwell and Choi, Yejin","The Curious Case of Neural Text Degeneration",
                  "2020","International Conference on Learning Representations","https://arxiv.org/abs/1904.09751",
                  kind="inproceedings",arxiv="1904.09751",checked_at="https://openreview.net/forum?id=rygGQyrFvH"),
    "gfnff":cross("gfnff",short_title="Robust atomistic modeling of materials, organometallic, and biochemical systems"),
    "nequip":cross("nequip",article="2453"),
    "lbfgsb":rec("Byrd, Richard H. and Lu, Peihuang and Nocedal, Jorge and Zhu, Ciyou","A Limited Memory Algorithm for Bound Constrained Optimization",
                 "1995","SIAM Journal on Scientific Computing","https://epubs.siam.org/doi/10.1137/0916069","10.1137/0916069","16","5","1190--1208"),
    "algorithm778":cross("algorithm778",short_title="Algorithm 778: L-BFGS-B: Fortran subroutines for large-scale bound-constrained optimization"),
    "fornberg":cross("fornberg"),
    "numpy":cross("numpy"),
    "scipy":cross("scipy"),
    "goldberg":cross("goldberg"),
    "reprosum":cross("reprosum",article="22"),
    "ieee754":rec("{IEEE}","IEEE Standard for Floating-Point Arithmetic","2019","IEEE Std 754-2019","https://standards.ieee.org/ieee/754/6210/",
                  "10.1109/IEEESTD.2019.8766229",kind="standard"),
    "pymatgen":rec("Ong, Shyue Ping and Richards, William Davidson and Jain, Anubhav and others",
                   "Python Materials Genomics (pymatgen): A robust, open-source python library for materials analysis","2013",
                   "Computational Materials Science","https://www.sciencedirect.com/science/article/pii/S0927025612006295",
                   "10.1016/j.commatsci.2012.10.028","68",pages="314--319"),
    "alignn":cross("alignn",article="185"),
    "bootstrap":rec("Efron, Bradley and Tibshirani, Robert J.","An Introduction to the Bootstrap",
                    "1993","New York: Chapman & Hall","https://doi.org/10.1201/9780429246593",
                    "10.1201/9780429246593",kind="book",publisher="Chapman & Hall",
                    checked_at="https://www.hms.harvard.edu/bss/neuro/bornlab/nb204/statistics/bootstrap.pdf"),
    "alexandria":rec("{Alexandria Materials Database}","Geometries optimized with PBE: datasets and OPTIMADE interface","",
                    "Alexandria","https://alexandria.icams.rub.de/datasets.html",kind="online",
                    checked_at="https://alexandria.icams.rub.de/pbe/v1/structures"),
    "archive":rec("{du17183}","SLICES / MatterGPT Inverse Generation: Research Archive","2026","GitHub",
                   "https://github.com/du17183/slices-inverse-generation/tree/new-server-rebuild-20261210-v2",
                   kind="online"),
}

def format_authors(author):
    chunks = author.replace("{","").replace("}","").split(" and ")
    if len(chunks) > 3:
        chunks = chunks[:3]+["et al."]
    def shorten(name):
        if "," not in name:
            return name
        last, first = name.split(",",1)
        initials="".join(part[0] for part in re.split(r"[\s.\-]+",first) if part)
        return f"{last.upper()} {initials}"
    return ", ".join(map(shorten,chunks))

def escape(s):
    s = unescape(re.sub(r"</?(?:i|b|em|sup|sub|jats:[^> ]+)>","",s))
    return re.sub(r"([&%#_])",r"\\\1",s)

def write():
    chapters=sorted((MAN/"chapters").glob("chapter*.tex"))
    assert len(chapters)==6
    keys = list(dict.fromkeys(k.strip() for p in chapters 
                for named in re.findall(r"\\cite\{([^{}]+)\}",p.read_text()) for k in named.split(",")))
    assert set(keys)==set(records), (set(keys)-set(records),set(records)-set(keys))
    kinds={"article":"J","inproceedings":"C","book":"M","standard":"S","online":"EB/OL","preprint":"EB/OL"}
    output=[r"\cleardoublepage",r"\phantomsection",r"\addcontentsline{toc}{chapter}{参考文献}",r"\begingroup",r"\raggedright",r"\setlength{\bibsep}{2pt}",r"\begin{thebibliography}{99}"]
    editable=[]
    index=[]
    for i,key in enumerate(keys,1):
        r=records[key]
        r={k:unescape(v) for k,v in r.items()}
        assert r["author"] and r["title"] and r["url"].startswith("https://")
        v=r["venue"] or r["publisher"]
        org = v + (", "+r["year"] if r["year"] else "")
        if r["volume"]:
            org += ", "+r["volume"]+("("+r["number"]+")" if r["number"] else "")
        location=r["article"] or r["pages"]
        if location:
            org += ": "+location
        if r["arxiv"]:
            org += ", arXiv:"+r["arxiv"]
        if r["kind"] in ("online","preprint"):
            org += f" [{DATE}]"
        if key == "archive":
            org += ", 固定标签 new-server-rebuild-20261210-v2"
        authors = format_authors(r["author"]).rstrip(".")
        document = kinds[r["kind"]]
        if r["kind"] == "inproceedings":
            line = f'{authors}. {r["title"]}[{document}]//{org}.'
        else:
            line = f'{authors}. {r["title"]}[{document}]. {org}.'
        if r["doi"]:
            link_text = "DOI: " + r["doi"]
            link = r"\mbox{\href{" + r["url"] + r"}{DOI: \nolinkurl{" + r["doi"] + "}}}"
        elif r["url"].startswith("https://arxiv.org/"):
            link_text = r["url"]
            link = r"\url{" + r["url"] + "}"
        elif r["kind"] == "inproceedings":
            if key in ("transformer","xgrammar"):
                link_text = "NeurIPS 2017" if key == "transformer" else "MLSys 2025"
                link = r"\href{" + r["url"] + "}{" + link_text + "}"
            else:
                link_text = r["url"]
                link = r"\url{" + r["url"] + "}"
        else:
            link_text = r["url"]
            link = (r"\href{" + r["url"] + "}{https://github.com/du17183/slices-inverse-generation}"
                    if key == "archive" else r"\url{" + r["url"] + "}")
            if key == "archive":
                link_text = r["url"]
        output += [r"\bibitem{"+key+"}",escape(line)+" "+link+"."]
        fields={k:r[k] for k in ("author","title","year","volume","number","doi","url") if r[k]}
        if r["kind"]=="article":
            fields["journal"]=v
        elif r["kind"]=="inproceedings":
            fields["booktitle"]=v
        elif r["kind"]=="book":
            fields["publisher"]=r["publisher"]
        else:
            fields["howpublished"]=v
        if location:fields["pages"]=location
        if r["arxiv"]:fields["eprint"]=r["arxiv"]
        fields["urldate"]=DATE
        kind = r["kind"] if r["kind"] in ("article","inproceedings","book") else "misc"
        editable.append("@"+kind+"{"+key+",\n"+",\n".join(f"  {k} = {{{escape(val) if k!='url' else val}}}" for k,val in fields.items())+"\n}")
        index.append(dict(index=i,key=key,**r,review_date=DATE,formatted=line,link_text=link_text))
    output.extend([r"\end{thebibliography}",r"\endgroup"])
    (MAN/"references.bib").write_text("\n\n".join(editable)+"\n")
    (MAN/"references.tex").write_text("\n".join(output)+"\n")
    with (EVID/"Thesis_Reference_Metadata.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(index[0]),lineterminator="\n")
        writer.writeheader();writer.writerows(index)

if __name__=="__main__":
    write()
