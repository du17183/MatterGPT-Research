#!/bin/bash
set -euo pipefail
repo="$1"
release=$(cd "$(dirname "$0")/.." && pwd)
base=880fd8574b86a9cd0e5d9e6b15cb5247a61faae0
head=$(git -C "$repo" rev-parse HEAD)
test "$(git -C "$repo" rev-parse HEAD^)" = "$base"
test "$(git -C "$repo" remote get-url origin)" = "https://github.com/du17183/slices-inverse-generation.git"
test "$(gh api repos/du17183/slices-inverse-generation/git/ref/heads/main --jq .object.sha)" = "$base"
git -C "$repo" -c http.version=HTTP/1.1 -c credential.helper= -c 'credential.helper=!gh auth git-credential' \
  push origin HEAD:refs/heads/main >"$release/logs/github_push.log" 2>&1
test "$(gh api repos/du17183/slices-inverse-generation/git/ref/heads/main --jq .object.sha)" = "$head"
python3 -B "$release/reproduction/verify_public.py" "$repo"
