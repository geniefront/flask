#!/usr/bin/env bash
set -euo pipefail

repo_dir="${1:-$HOME/Documents/GitHub/flask-workshop}"
remote='https://github.com/pallets/flask.git'
commit='22d924701a6ae2e4cd01e9a15bbaf3946094af65'

if [[ -e "$repo_dir" || -L "$repo_dir" ]]; then
  printf 'Target already exists: %s\nChoose a new path.\n' "$repo_dir" >&2
  exit 1
fi

mkdir -p "$repo_dir"
git -C "$repo_dir" init --quiet
git -C "$repo_dir" remote add origin "$remote"
git -C "$repo_dir" fetch --no-tags --depth=1 origin "$commit"
git -C "$repo_dir" switch --create workshop-base "$commit"
test "$(git -C "$repo_dir" rev-parse HEAD)" = "$commit"
printf 'Repository: %s\nBranch: workshop-base\nCommit: %s\n' "$repo_dir" "$commit"
