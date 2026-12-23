#!/usr/bin/env bash
set -euo pipefail
thesis_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
thesis_build="$(mktemp -d)"
trap 'rm -r -- "$thesis_build"' EXIT
if [[ -n "${TEXROOT:-}" ]]; then
  export PATH="$TEXROOT/bin/x86_64-linux:$PATH"
  export TEXMFHOME="${TEXMFHOME:-$TEXROOT/texmf-local}"
  export TEXMFVAR="${TEXMFVAR:-$TEXROOT/texmf-var}"
fi
mkdir -p "$thesis_root/pdf" "$thesis_root/validation"
cd "$thesis_root/manuscript"
for i in 1 2 3; do
  xelatex -interaction=nonstopmode -halt-on-error -file-line-error -no-shell-escape \
      -output-directory="$thesis_build" -jobname=thesis_revision1 main.tex \
      > "$thesis_root/validation/XeLaTeX_pass${i}.log" 2>&1
done
if grep -Eq 'Missing character|undefined citations|undefined references|Citation .* undefined|Reference .* undefined' \
    "$thesis_root/validation/XeLaTeX_pass3.log"; then
  exit 2
fi
cp "$thesis_build/thesis_revision1.pdf" "$thesis_root/pdf/thesis_revision1.pdf"
for kind in toc lof lot aux; do
  cp "$thesis_build/thesis_revision1.$kind" "$thesis_root/validation/typeset.$kind"
done
