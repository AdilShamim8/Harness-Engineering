#!/usr/bin/env bash
# Commit and push ONE logical unit (ADR-009), then verify the push.
#
#   bash scripts/dev/commit_one.sh <path> [<path> ...] <message>
#
# The listed paths are staged alone, so a commit never picks up unrelated
# work (a directory stages every change under it, so pass individual files
# for one-change-per-commit). File modes are normalised to 644 first: sandbox
# restores can flip every file to 755, which would turn a content commit into
# a mode-only diff. A staged change that looks like a credential is refused:
# a secret in history cannot be removed without rewriting that history.
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"

if [ "$#" -lt 2 ]; then
  echo "usage: commit_one.sh <path> [<path> ...] <message>" >&2
  exit 2
fi
message="${*: -1}"
paths=("${@:1:$#-1}")

for path in "${paths[@]}"; do
  if [ -d "$path" ]; then
    find "$path" -type f -exec chmod 644 {} +
  elif [ -e "$path" ]; then
    chmod 644 "$path"
  fi
done

git add -- "${paths[@]}"
if git diff --cached --quiet; then
  echo "nothing to commit for: ${paths[*]}" >&2
  exit 1
fi
if git diff --cached --summary | grep -q 'mode change'; then
  echo "refusing to commit a mode change:" >&2
  git diff --cached --summary | grep 'mode change' >&2
  git reset -q -- "${paths[@]}"
  exit 1
fi
if git diff --cached | grep -qE '^\+.*(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY)'; then
  echo "refusing to commit: the staged change looks like it contains a credential" >&2
  git reset -q -- "${paths[@]}"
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
