#!/usr/bin/env bash
# Run in a separate sibling. Never overwrite the archived measurements.
set -eo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
cd "$here"
sha256sum --quiet -c config/upstream.sha256 config/frozen.sha256
(cd ../innovation2-batch12 && sha256sum --quiet -c Batch12_SHA256SUMS)
(cd .. && sha256sum --quiet -c "$here/raw/inputs.sha256")
dest=$(mktemp -d "$here/../replay-b13-XXXXXXXX")
echo "Replay directory $dest"
cp -r src config "$dest/"
cd "$dest"
mkdir -p data raw/mpl logs
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
export MPLCONFIGDIR=$PWD/raw/mpl
export PYTHONDONTWRITEBYTECODE=1
for phase in sources ledger endpoints analyze cross profile13 deadlines supplement search validate
do
 echo "Running $phase"
 python -Bu "src/$phase.py" >"logs/$phase.log" 2>&1 || { tail -20 "logs/$phase.log"; exit 1; }
done
sha256sum --quiet -c config/frozen.sha256 config/upstream.sha256
for file in data/*.csv raw/*.jsonl raw/*.csv raw/inputs.sha256 raw/sequences.json raw/non_native.json config/upstream.sha256
do
 if [ "$file" = data/cpu.csv ]; then continue; fi
 cmp "$file" "$here/$file"
done
echo "PASS for deterministic records and frozen inputs"
