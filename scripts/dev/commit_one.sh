#!/usr/bin/env bash
# Commit and push ONE logical unit (ADR-009), then verify the push.
#
#   bash scripts/dev/commit_one.sh <path> <message> [--type-check]
#
# The path is staged alone (a directory stages every change under it, so pass
# individual files for one-change-per-commit). File modes are normalised to
# 644 first: sandbox restores can flip every file to 755, which would turn a
# content commit into a mode-only diff.
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"

path="${1:?usage: commit_one.sh <path> <message>}"
message="${2:?usage: commit_one.sh <path> <message>}"

if [ -d "$path" ]; then
  find "$path" -type f -exec chmod 644 {} +
elif [ -e "$path" ]; then
  chmod 644 "$path"
fi

git add -- "$path"
if git diff --cached --quiet -- "$path"; then
  echo "nothing to commit for: $path" >&2
  exit 1
fi
if git diff --cached --summary | grep -q 'mode change'; then
  echo "refusing to commit a mode change:" >&2
  git diff --cached --summary | grep 'mode change' >&2
  git reset -q -- "$path"
  exit 1
fi

git commit -q -m "$message"
git push -q origin HEAD
git fetch -q origin
local_sha="$(git rev-parse HEAD)"
remote_sha="$(git rev-parse origin/main)"
if [ "$local_sha" != "$remote_sha" ]; then
  echo "push not confirmed for $local_sha (origin/main is $remote_sha)" >&2
  exit 1
fi
echo "pushed $(git rev-parse --short HEAD)  $(git log -1 --format=%s)"
