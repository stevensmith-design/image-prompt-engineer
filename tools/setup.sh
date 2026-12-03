#!/bin/sh
# One-time setup for a clone of this repo: use the repo's git hooks in .githooks/.
set -e
cd "$(dirname "$0")/.."
git config core.hooksPath .githooks
echo "Git hooks enabled (core.hooksPath = .githooks)."
