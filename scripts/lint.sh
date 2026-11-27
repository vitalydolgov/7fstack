#!/usr/bin/env bash
# Lint all Markdown files in the repo with the bundled markdown-style config.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

npx --yes markdownlint-cli2 \
  --config "$repo_root/skills/markdown-style/assets/markdownlint.json" \
  "**/*.md"
