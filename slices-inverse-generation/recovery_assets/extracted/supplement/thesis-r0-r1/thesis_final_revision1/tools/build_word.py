"""Create an editable review DOCX from the same chapters, tables, and labels."""
import csv
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
MAN=ROOT/"manuscript"
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
WP="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
M="http://schemas.openxmlformats.org/officeDocument/2006/math"


def read(path):
    return (MAN/path).read_text()


def expand(txt):
    return re.sub(r"\\input\{([^{}]+)\}",lambda m:read(m[1]+".tex"),txt)


def structure(captions, nums, txt):
    def floats(match):
        kind, body = match[1],match[2]
        label = re.search(r"\\label\{([^}]+)\}",body)
        labels = {"figure":"图","table":"表","algorithm":"算法"}
        cap = re.search(r"\\bicaption\{([^{}]+)\}\{([^{}]+)\}",body)
        if cap is None:
            cap = re.search(r"\\caption\{([^{}]+)\}",body)
        assert label and cap, (kind,body[:200])
        lead = labels[kind]+" "+nums[label[1]]+" "+cap[1]
        if cap.lastindex==2:
            lead += " ("+cap[2]+")"
        if kind!="algorithm":
            captions.setdefault(kind,[]).append(lead)
        body = body[:cap.start()] + body[cap.end():]
        body = re.sub(r"\\label\{[^}]+\}|\\centering|\\tablepartsuffix\{[^}]+\}|\\addtocounter\{table\}\{[^}]+\}", "", body)
        if kind=="algorithm":
            body = re.sub(r"\\(?:begin|end)\{algorithmic\}(?:\[1\])?","",body)
            lines=[]
            for raw in body.strip().splitlines():
                if raw.startswith(r"\REQUIRE "): lines.append(r"\item 输入 "+raw[9:])
                elif raw.startswith(r"\STATE "): lines.append(r"\item "+raw[7:])
                elif raw.startswith((r"\IF{",r"\WHILE{",r"\FOR{")):
                    lead_word=next(x for x in ("IF","WHILE","FOR") if raw.startswith("\\"+x+"{"))
                    lines.append(r"\item "+{"IF":"如果 ","WHILE":"当 ","FOR":"遍历 "}[lead_word]+raw[len(lead_word)+2:-1])
                elif raw==r"\ELSE":
                    lines.append(r"\item 否则")
            body="\n".join([r"\begin{enumerate}",*lines,r"\end{enumerate}"])
        if kind=="figure":
            body=re.sub(r"\\includegraphics\[[^\]]+\]\{([^}]+)\.pdf\}",
                        r"\\includegraphics[width=0.96\\linewidth]{\1.png}",body)
        return "\n\n"+(body+"\n\n"+lead if kind=="figure" else lead+"\n\n"+body)+"\n\n"
    return re.sub(r"\\begin\{(figure|table|algorithm)\}(?:\[[^\]]+\])?([\s\S]*?)\\end\{\1\}",floats,txt)


def create_pandoc_source():
    refs = {r["key"]:r for r in csv.DictReader((ROOT/"evidence/Thesis_Reference_Metadata.csv").open())}
    aux=(ROOT/"validation/typeset.aux").read_text()
    labels=dict(re.findall(r"\\newlabel\{([^}]+)\}\{\{([^}]+)\}",aux.replace("{}", "")))
    front = read("frontmatter/abstracts.tex")
    front = front.replace(r"\begin{ChineseAbstract}",r"\section*{摘要}").replace(r"\end{ChineseAbstract}","")
    front = front.replace(r"\begin{EnglishAbstract}",r"\section*{ABSTRACT}").replace(r"\end{EnglishAbstract}","")
    front = re.sub(r"\\ChineseKeywords\{([^}]+)\}",r"\\textbf{关键词}\\quad \1",front)
    front = re.sub(r"\\EnglishKeywords\{([^}]+)\}",r"\\textbf{Keywords}\\quad \1",front)
    chs=sorted((MAN/"chapters").glob("chapter*.tex"))
    body=[]
    for index, path in enumerate(chs,1):
        txt=expand(path.read_text())
        txt=re.sub(r"\\chapter\{([^{}]+)\}",lambda m:r"\section{第"+str(index)+"章 "+m[1]+"}",txt,count=1)
        # The chapter heading just promoted to a section must remain level 1.
        first=txt.split("\n",1)[0]
        counters=[0,0]
        old=expand(path.read_text())
        old=old.split("\n",1)[1]
        def number_heading(match):
            if match[1]=="section":
                counters[0]+=1; counters[1]=0
                return r"\subsection{"+f"{index}.{counters[0]} "+match[2]+"}"
            counters[1]+=1
            return r"\subsubsection{"+f"{index}.{counters[0]}.{counters[1]} "+match[2]+"}"
        rest=re.sub(r"\\(subsection|section)\{([^{}]+)\}",number_heading,old)
        body.append(first+"\n"+rest)
    add=[]
    for code,path in (("A","appendices/reproducibility.tex"),("B","appendices/extra_results.tex")):
        txt=read(path)
        txt=re.sub(r"\\section\{([^{}]+)\}",r"\\subsection{\1}",txt)
        txt=re.sub(r"\\chapter\{([^{}]+)\}",lambda m:r"\section{附录 "+code+" "+m[1]+"}",txt)
        add.append(txt)
    caps={}
    result=structure(caps,labels,"\n".join(body+add))
    result=re.sub(r"\\eqref\{([^}]+)\}",lambda m:"("+labels[m[1]]+")",result)
    result=re.sub(r"\\ref\{([^}]+)\}",lambda m:labels[m[1]],result)
    result=re.sub(r"\\cite\{([^}]+)\}",lambda m:r"\textsuperscript{["+ ",".join(
                  refs[k.strip()]["index"] for k in m[1].split(","))+"]}",result)
    def number_equation(match):
        text = match[1]
        label = re.search(r"\\label\{([^}]+)\}",text)
        if label is None:
            return match[0]
        content = text[:label.start()]+text[label.end():]
        return "\\[\n"+content.strip()+"\n\\]\n\n("+labels[label[1]]+")\n"
    result=re.sub(r"\\begin\{equation\}([\s\S]*?)\\end\{equation\}",number_equation,result)
    result=re.sub(r"\\label\{[^}]+\}","",result)
    result=re.sub(r"\\begin\{align\}",r"\\begin{align*}",result)
    result=re.sub(r"\\end\{align\}",r"\\end{align*}",result)
    # Display math remains native OMML. TeX numbered labels persist in references.
    varlist=read("frontmatter/symbols.tex").replace(r"\chapter*",r"\section*")
    varlist=re.sub(r"\\addcontentsline\{toc\}\{chapter\}\{[^}]+\}","",varlist)
    lists=""
    for k in ("figure","table"):
        lists+=r"\section*{"+("图目录" if k=="figure" else "表目录")+"}\n"
        lists+="\n\n".join(caps[k])+"\n\n"
    bibliography=r"\section{参考文献}"+"\n\n"
    for r in refs.values():
        line=r["formatted"].replace("&",r"\&").replace("_",r"\_")
        link_text = r["link_text"].replace("&", r"\&").replace("_", r"\_")
        bibliography += f'[{r["index"]}] {line}' + r" \href{" + r["url"] + "}{" + link_text + "}.\n\n"
    body_end = result.find(r"\section{附录 A ")
    assert body_end>0
    result=result[:body_end]+bibliography+result[body_end:]
    template = read("ustbthesis.cls")
    declarations = {}
    for command, heading in (("originalityDeclaration", "独创性声明"), ("authorityDeclaration", "学位论文使用授权")):
        text = template.split("\\DeclareDocumentCommand{\\" + command + "}", 1)[1]
        text = re.split(r"\n\\v(?:space|skip)", text.split(r"\pagestyle{empty}", 1)[1], maxsplit=1)[0]
        declarations[heading] = "\n".join(line for line in text.splitlines() if not line.startswith("%")).strip()
    signature_block = "\n\n".join(
        r"\section{" + heading + "}\n" + text + "\n\n[签名和日期待填写。]"
        for heading, text in declarations.items())
    return "\n".join([r"""\documentclass{article}
\usepackage{amsmath,amssymb}
\title{面向晶体材料逆向设计的结构约束生成与高效几何重建方法研究}
\author{作者、导师、学院及学号待填}
\date{}
\begin{document}
\maketitle
Research on Structure-Constrained Generation and Efficient Geometric Reconstruction for Inverse Design of Crystalline Materials

北京科技大学研究生学位论文编辑稿

研究生、学号、导师、指导小组、专业、提交日期、密级、中图分类号及 UDC 均待填写。
""",front,lists,varlist,result,r"""\section{致谢}
[待作者填写。]
\section{作者简历及在学研究成果}
[待作者填写。]
""", signature_block, r"""\section{学位论文数据集}
论文题目、语种、关键词及实验资产见封面、摘要与复现附录。学位类别、培养单位细项、资助、提交日期、密级、分类号、UDC、评阅及授权字段待填写。
\end{document}"""])


def apply_word_style(path,dest):
    ET.register_namespace("w",W)
    with ZipFile(path) as original, ZipFile(dest,"w",ZIP_DEFLATED) as output:
        doc=ET.fromstring(original.read("word/document.xml"))
        style=ET.fromstring(original.read("word/styles.xml"))
        assert len(doc.findall(".//{"+W+"}tbl"))>=11
        assert len(doc.findall(".//{"+WP+"}inline"))==6
        assert len(doc.findall(".//{"+M+"}oMath"))>=60
        alltext="".join(n.text or "" for n in doc.iter("{"+W+"}t"))
        for anchor in ("第1章 绪论","第6章 总结与展望","51/51","70.50","参考文献","致谢"):
            assert anchor in alltext,anchor
        for fonts in style.iter("{"+W+"}rFonts"):
            key="{"+W+"}eastAsiaTheme"
            fonts.attrib.pop(key,None)
            fonts.set("{"+W+"}eastAsia","SimSun")
        # Keep the DOCX editable. The department-class PDF controls final layout.
        for member in original.infolist():
            data=original.read(member)
            if member.filename=="word/styles.xml":
                data=ET.tostring(style,encoding="us-ascii",xml_declaration=True)
            output.writestr(member,data)


def main(pandoc,datadir):
    with TemporaryDirectory() as directory:
        tmp=Path(directory)
        source=tmp/"thesis.tex"
        source.write_text(create_pandoc_source())
        out=tmp/"thesis.docx"
        cmd=[pandoc,"--from=latex","--to=docx","--standalone","--toc","--toc-depth=3",
             "--resource-path="+str(MAN),"--metadata=lang:zh-CN","--metadata=toc-title:目录",
             str(source),"-o",str(out)]
        if datadir: cmd.insert(1,"--data-dir="+datadir)
        subprocess.run(cmd,check=True,cwd=MAN)
        apply_word_style(out,ROOT/"word/thesis_revision1.docx")

if __name__=="__main__":
    main(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else "")
