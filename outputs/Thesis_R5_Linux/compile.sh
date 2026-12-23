#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if test -n "${TEXROOT:-}"; then export PATH="$TEXROOT/bin/x86_64-linux:$PATH";fi
mkdir -p build/tex logs
source scripts/fonts.sh
for name in thesis_revision5 thesis_revision5_blind;do
  for pass in 1 2 3;do
    xelatex -interaction=nonstopmode -halt-on-error -file-line-error -no-shell-escape -output-directory=build/tex "$name.tex" >"logs/$name-$pass.log" 2>&1 || { tail -25 "logs/$name-$pass.log";exit 1; }
  done
  if grep -E 'undefined references|undefined citations|Citation .* undefined|Reference .* undefined|Missing character|multiply defined' "logs/$name-3.log";then exit 2;fi
  cp "build/tex/$name.pdf" .
  grep 'Output written' "logs/$name-3.log"
done
