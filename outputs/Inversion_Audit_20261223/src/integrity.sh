set -euo pipefail
source env.sh
H=$R/outputs/Thesis_Phase2_20261222
(cd "$R";sha256sum --quiet -c "$H/config/input.sha256");echo phase2_OK
(cd "$H";sha256sum --quiet -c config/c2.sha256);echo C2_OK
(cd "$R"/outputs/B3_Special_20261218;sha256sum --quiet -c B3_SHA256SUMS);echo B3_OK
(cd "$R"/outputs/thesis-r2;sha256sum --quiet -c RELEASE_SHA256SUMS);echo R2_OK
for f in "$P" "$G" "$OLD" "$LAST" "$PRE"; do (cd "$f";sha256sum --quiet -c SHA256SUMS); echo "$f OK";done
git -C "$X" diff --quiet HEAD;echo tracked_OK
