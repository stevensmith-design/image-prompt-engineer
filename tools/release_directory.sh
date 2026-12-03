#!/bin/sh
# Prepare a release of the directory edition (plugin/) on the directory branch.
#   1. syncs plugin/ from image-prompt-engineer/ and checks it
#   2. if plugin/ differs from origin/directory and the version wasn't raised: bumps the patch version,
#      adds a plugin/CHANGELOG.md entry and commits on main
#   3. fast-forwards the local directory branch to main
# It never pushes: it prints the push commands at the end.
set -e
cd "$(dirname "$0")/.."

branch=$(git symbolic-ref --short -q HEAD || echo "")
if [ "$branch" != "main" ]; then
  echo "release: run this on main (you're on '${branch:-a detached HEAD}')." >&2
  exit 1
fi
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "release: commit or stash your changes first." >&2
  git status --short --untracked-files=no >&2
  exit 1
fi

echo "release: fetching origin to compare with origin/directory"
git fetch --no-tags origin

python3 tools/sync_plugin.py
python3 tools/sync_plugin.py --check --version-warning
python3 tools/sync_plugin.py --release-prep
python3 tools/sync_plugin.py --check

if [ -n "$(git status --porcelain -- plugin/)" ]; then
  version=$(python3 -c 'import json; print(json.load(open("plugin/.claude-plugin/plugin.json"))["version"])')
  git add plugin/
  git commit -m "Directory edition $version"
fi

if git rev-parse --verify --quiet refs/remotes/origin/directory >/dev/null; then
  if ! git merge-base --is-ancestor origin/directory main; then
    echo "release: origin/directory has commits that aren't on main; can't fast-forward. Sort that out by hand." >&2
    exit 1
  fi
fi
if git rev-parse --verify --quiet refs/heads/directory >/dev/null; then
  if ! git merge-base --is-ancestor directory main; then
    echo "release: the local directory branch has commits that aren't on main; can't fast-forward." >&2
    exit 1
  fi
  git branch -f directory main
  echo "release: fast-forwarded directory to main ($(git rev-parse --short main))"
else
  git branch directory main
  echo "release: created directory from main ($(git rev-parse --short main))"
fi

echo
echo "Nothing has been pushed. To publish, run:"
echo "  git push origin main"
echo "  git push origin directory"
