#!/usr/bin/env bash
# Baut die drei ZIPs für ein Release nach dist/. Mit einem Tag als Argument
# prüft das Skript zuerst, ob es zu beiden Manifesten passt.
set -euo pipefail
cd "$(dirname "$0")/.."

plugin=plugins/mm-unsloop
if [[ $# -gt 0 ]]; then
  for manifest in "$plugin/.claude-plugin/plugin.json" "$plugin/plugin.json"; do
    version=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["version"])' "$manifest")
    if [[ $1 != "v$version" ]]; then
      echo "Fehler: Tag $1 passt nicht zu Version $version in $manifest" >&2
      exit 1
    fi
  done
fi

rm -rf dist
mkdir dist
# git archive nimmt nur eingecheckte Dateien, auch die in versteckten Ordnern.
git archive --format=zip --prefix=mm-unsloop/ -o dist/mm-unsloop-plugin.zip "HEAD:$plugin"
for skill in at-unsloop en-unsloop; do
  git archive --format=zip --prefix="$skill/" -o "dist/$skill.zip" "HEAD:$plugin/skills/$skill"
done
ls -l dist
