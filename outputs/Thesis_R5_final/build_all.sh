#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export USTB_MODE="${1:-auto}"
export DPY="${DPY:-python3}"
: "${PY:=python3}"
source scripts/fonts.sh
cp build/font-list.json results/FontList.json
touch build/repaint.started
for script in phase1 additions methods;do
 "$PY" "figure_sources/$script.py" >"logs/fig-$script.log" 2>&1 || { tail -15 "logs/fig-$script.log";exit 1; }
 if grep -E 'does not have a glyph|Glyph .*missing|findfont: Font family' "logs/fig-$script.log";then exit 1;fi
done
n=0
for x in figures/*.svg figures/*.pdf;do
 if [[ ! "$x" -nt build/repaint.started ]];then echo "Unrefreshed figure $x";exit 2;fi
 n=$((n+1))
done
test "$n" -eq 44
echo "Repainted all $n SVG/PDF files"
bash compile.sh
for f in figures/*.pdf;do pdftoppm -scale-to 2100 -singlefile -png "$f" "build/fig/$(basename "$f" .pdf)";done
export R5_RASTER_READY=1
for v in full blind;do bash scripts/wrun.sh "$v";done
"$DPY" scripts/pages.py thesis_revision5.pdf pdf
"$DPY" scripts/pages.py thesis_revision5_blind.pdf bl
