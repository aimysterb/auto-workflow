#!/usr/bin/env bash
# Create a fresh sandbox copy of the toy project as its own git repository.
#   bash examples/make-toy.sh [destination]     (default: sandbox/todo-cli)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${1:-$here/../sandbox/todo-cli}"
if [ -e "$dest" ]; then
  echo "$dest already exists; remove it or pass another destination" >&2
  exit 1
fi
mkdir -p "$dest"
cp -r "$here/todo-cli/." "$dest/"
cd "$dest"
git init -q -b main
# .workflow/ is the driver's state and deliberately stays out of git.
git add README.md .gitignore
git commit -q -m "Toy project: spec"
echo "Created $(pwd)"
