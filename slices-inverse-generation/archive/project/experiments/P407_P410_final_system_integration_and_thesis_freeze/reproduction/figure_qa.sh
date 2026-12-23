#!/usr/bin/env bash
set -euo pipefail
# Use the Python figure QA environment, with installed PyMuPDF.
skill="$1"
python="$2"
mkdir -p figures/qa
"$python" "$skill/validate_figure.py" --backend python src/figures.py > figures/qa/source_validation.txt
for path in figures/*.pdf; do
    [ -e "$path" ] || continue
    name=$(basename "$path" .pdf)
    "$python" "$skill/audit_pdf_text.py" --min-pt 5 --json "$path" > "figures/qa/${name}_font.json"
    "$python" "$skill/audit_figure_collisions.py" --json --json-out "figures/qa/${name}_collision.json" "$path" > "figures/qa/${name}_collision.stdout"
done
