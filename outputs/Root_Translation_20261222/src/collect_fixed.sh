set -euo pipefail
source env.sh
sha256sum --quiet -c config/draw.lock
sha256sum --quiet -c config/roster.lock
# Run outside src to select the original Phase 2 bench imported by bridge.
cp src/collect.py build/collect.py
sed 's@src/collect.py@build/collect.py@' src/assets.sh >build/assets.sh
bash build/assets.sh
