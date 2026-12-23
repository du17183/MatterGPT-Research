from pathlib import Path as P
import re
H=P('../Thesis_R3')
a=(H/'thesis_revision3.tex').read_text().replace(r'\documentclass{ustbthesis}',r'''\newif\ifanonymous
\ifdefined\BlindEdition\anonymoustrue\fi
\documentclass{ustbthesis}''')
a=a.replace(r'\Author{[待填]}',r'''\input{frontmatter/identity}
\ifanonymous
\Author{}\StudentCode{}\Supervisor{}\EnglishAuthor{}\EnglishSupervisor{}
\fi''')
a=re.sub(r'^\\(?:EnglishAuthor|StudentCode|Supervisor|EnglishSupervisor|Major|College|Date|SubmissionDate)\{.*?\}\n','',a,flags=re.M)
a=a.replace(r'\SecondPage'+'\n'+r'\ThirdPage',r'''\ifanonymous\else\SecondPage\ThirdPage\fi
\linespread{1.30}\selectfont
\setlength{\parindent}{2em}
\setlength{\parskip}{0.20\baselineskip plus 0.2pt minus 0.3pt}''')
a=a.replace(r'\tableofcontents',r'''\begingroup\setlength{\parskip}{0pt}\tableofcontents\clearpage\endgroup''')
a=a.replace(r'\input{frontmatter/symbols}',r'\input{frontmatter/symbols}').replace('图目录','插图清单').replace('表目录','附表清单')
a=a.replace(r'\chapter*{插图清单}',r'\begingroup\setlength{\parskip}{0pt}\chapter*{插图清单}').replace(r'\input{frontmatter/symbols}',r'\clearpage\endgroup'+'\n'+r'\input{frontmatter/symbols}')
a=a.replace(r'\mainmatter',r'\mainmatter'+'\n'+r'\setlength{\parskip}{.20\baselineskip plus .2pt minus .4pt}')
a=a.replace(r'\input{references}',r'\begingroup\setlength{\parskip}{0pt}\input{references}\endgroup')
a=a.split('谨向')[0]+r'''\ifanonymous\else
\input{frontmatter/thanks}
\fi
\cleardoublepage
\chapter*{作者简历及在学研究成果}
\addcontentsline{toc}{chapter}{作者简历及在学研究成果}
\ifanonymous
\noindent 姓名：[本论文作者]\par
\noindent 学号：[论文作者学号]\par
\noindent 导师：[本论文导师]
\else
\input{frontmatter/resume}
\fi
\postDeclarations
\DatasetInfo
\end{document}
'''
P('thesis_revision4.tex').write_text(a)
P('thesis_revision4_blind.tex').write_text(r'''\def\BlindEdition{1}
\input{thesis_revision4.tex}
''')
c=(H/'ustbthesis.cls').read_text().replace('table,hyperref','table').replace(r'\renewcommand{\baselinestretch}{1.5}',r'\renewcommand{\baselinestretch}{1.3}')
c=c.replace('独创性声明','独创性说明').replace(r'\noindent 备注：提交时须有作者亲笔签名！','')
c=c.replace(r'%\vfill \centerline{\bfseries\zihao{0}\ziju{0.5} {\kaishu 博士学位论文}}','')
c=c.replace(r'\linespread{1.3}',r'\linespread{1.3}').replace('beforeskip=0pt','beforeskip=17pt')
c=c.replace(r'\setmainfont[BoldFont=lmroman10-bold.otf,ItalicFont=lmroman10-italic.otf,BoldItalicFont=lmroman10-bolditalic.otf]{lmroman10-regular.otf}',r'''\IfFontExistsTF{Times New Roman}{\setmainfont{Times New Roman}}{\IfFontExistsTF{Liberation Serif}{\setmainfont{Liberation Serif}}{\setmainfont{lmroman10-regular.otf}}}''')
c=c.replace(r'\ifdefined\ustbUseSchoolFonts\setCJKmainfont',r'\IfFontExistsTF{SimSun}{\def\ustbUseSchoolFonts{yes}}{}\ifdefined\ustbUseSchoolFonts\setCJKmainfont').replace(r'\ifdefined\ustbUseSchoolFonts\setmainfont{Times New Roman}\else','').replace(r'{lmroman10-regular.otf}}}\fi',r'{lmroman10-regular.otf}}}')
c=c.replace(r'\ustb@EnglishTitle'+'\n\n'+r'\vskip17pt',r'\ustb@EnglishTitle'+'\n\n'+r'\vskip8pt')
c=c.replace(r'\begin{center}'+'\n'+r'\zihao{-3}\bfseries\ustb@EnglishTitle',r'''\linespread{1.2}\selectfont
\setlength{\parskip}{.15\baselineskip}
\begin{center}
\zihao{-3}\bfseries\ustb@EnglishTitle''')
c=c.replace('独创性说明}\n\\vskip16.5pt\n\\pagestyle{empty}','独创性说明}\n\\vskip16.5pt\n\\pagestyle{fancy}').replace('关于论文使用授权的说明}\n\\vskip16.5pt\n\\pagestyle{empty}','关于论文使用授权的说明}\n\\vskip16.5pt\n\\pagestyle{fancy}')
c=c.replace('保留送\n交论文','保留送交论文').replace('可以\n采用影印','可以采用影印')
c=c.replace(r'\multicolumn2{|l|}{学位授予单位名称*}',r'\multicolumn2{|l|}{学位授予单位名称*}').replace(r'& & & & \\\hline'+'\n'+r'\multicolumn2{|l}{论文题名*}',r'\multicolumn2{|l|}{北京科技大学}& 10008& &硕士\\\hline'+'\n'+r'\multicolumn2{|l}{论文题名*}')
c=c.replace(r'\multicolumn5{|l|}{} \\\hline',r'\multicolumn2{|l|}{材料逆向生成研究}&\multicolumn2{|l|}{\makecell[l]{Research on Inverse\\Materials Generation}}&中文\\\hline')
c=c.replace(r'\multicolumn3{|l|}{作者姓名*} & \multicolumn2{|l|}{学号*}',r'\multicolumn3{|l|}{作者姓名*　\ifanonymous [本论文作者]\fi} & \multicolumn2{|l|}{学号*　\ifanonymous [论文作者学号]\fi}').replace(r'{导师姓名*}',r'{导师姓名*　\ifanonymous [本论文导师]\fi}')
c=c.replace(r'\wideunderline[4em]{}\hfill'+'\n'+r'单位',r'\wideunderline[4em]{\ustb@Supervisor}\hfill'+'\n'+r'单位',1)
P('ustbthesis.cls').write_text(c)

