#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if test -n "${TEXROOT:-}";then export PATH="$TEXROOT/bin/x86_64-linux:$PATH";fi
command -v xelatex >/dev/null || { echo '请提供带有 ctex、Fandol 及学校模板所需包的 XeLaTeX。';exit 1; }
mkdir -p build/tex logs
for i in 1 2 3;do
 xelatex -interaction=nonstopmode -halt-on-error -no-shell-escape -file-line-error -output-directory=build/tex thesis_revision3.tex > "logs/typeset$i.log" 2>&1 || { tail -25 "logs/typeset$i.log";exit 1; }
done
if grep -Ei 'Missing character|undefined citations|undefined references|Citation .* undefined|Reference .* undefined|multiply defined' logs/typeset3.log;then exit 2;fi
cp build/tex/thesis_revision3.pdf .
grep 'Output written' logs/typeset3.log
