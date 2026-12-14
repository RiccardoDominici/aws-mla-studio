#!/usr/bin/env bash
# Pubblica sul vecchio progetto Pages (mla-c01-studio) il solo redirect verso
# mla-studio.pages.dev. Nessun file statico: ogni richiesta passa dalla Function.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
stage="$(mktemp -d)"; trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/site"
cp -R "$here/functions" "$stage/functions"
echo '{"version": 1, "include": ["/*"], "exclude": []}' > "$stage/site/_routes.json"
cd "$stage"
npx wrangler pages deploy site --project-name mla-c01-studio --branch main --commit-dirty=true "$@"
