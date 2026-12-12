#!/usr/bin/env bash
# deploy.sh — pubblica il sito su Cloudflare Pages.
#
# Perché non `wrangler pages deploy .` direttamente: wrangler carica TUTTA la
# cartella e Pages rifiuta i file oltre 25 MiB. Nella cartella audio/ restano i
# .wav della sintesi TTS (fino a ~120 MiB l'uno): sono sorgenti rigenerabili, il
# player usa solo gli .mp3. Si copia quindi il solo sito in una cartella
# temporanea e si pubblica quella, così l'esclusione vale sempre e non dipende
# dal fatto che i .wav esistano o dal loro peso.
#
# Uso: tools/deploy.sh [argomenti extra per wrangler pages deploy]
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
stage="$(mktemp -d)"
site="$stage/site"
trap 'rm -rf "$stage"' EXIT

# Solo ciò che il sito serve: file statici, content/, audio mp3, functions,
# _routes.json. Restano fuori sorgenti TTS, cache, tooling e dotfile di lavoro.
rsync -a \
  --exclude '.git' \
  --exclude '.wrangler' \
  --exclude '.tts-cache' \
  --exclude '.venv-tts' \
  --exclude 'node_modules' \
  --exclude '__pycache__' \
  --exclude '.DS_Store' \
  --exclude 'tools' \
  --exclude 'migrations' \
  --exclude 'functions' \
  --exclude 'wrangler.toml' \
  --exclude 'docs' \
  --exclude 'audio/*.wav' \
  --exclude 'audio/*.lock' \
  --exclude '*.md' \
  --exclude 'session-*' \
  --exclude 'opencode.json' \
  "$repo"/ "$site"/

# Functions e config dei binding (database dei voti) stanno accanto al sito, non
# dentro: così wrangler.toml e il sorgente delle Functions non vengono serviti
# come file statici. pages_build_output_dir punta alla cartella del sito.
cp -R "$repo/functions" "$stage/functions"
sed 's|^pages_build_output_dir = .*|pages_build_output_dir = "./site"|' "$repo/wrangler.toml" > "$stage/wrangler.toml"

echo "Deploy di $(du -sh "$site" | cut -f1) di sito da $site"
cd "$stage"
npx wrangler pages deploy --project-name mla-c01-studio --branch main --commit-dirty=true "$@"
