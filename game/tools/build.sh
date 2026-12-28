#!/bin/bash
# Builds everything a release needs into $1: LastTide.exe (the launcher), art.pck, game.pck and manifest.json.
# Needs GODOT (path to the Godot 4.7.1 editor) with its export templates installed.
set -euo pipefail
OUT=$(mkdir -p "$1" && cd "$1" && pwd); cd "$(dirname "$0")/.."; HERE=$PWD; BUILD=${2:-dev}; GODOT=${GODOT:-godot}
# The launcher is its own small project, with its own copy of ui/, so a newer game can never clash with an older launcher.
L=$(mktemp -d); mkdir -p "$L/launcher"; cp -r launcher/. "$L/launcher/"; cp -r ui "$L/launcher/ui"; cp project.godot "$L/"; mv "$L/launcher/export_presets.cfg" "$L/"; find "$L" -name '*.import' -delete -o -name '*.uid' -delete
sed -i 's#res://ui/#res://launcher/ui/#g' "$L"/launcher/*.gd "$L"/launcher/ui/*.gd
run() { local log; log=$(mktemp); if ! timeout "${LIMIT:-1500}" "$GODOT" --headless "$@" >"$log" 2>&1 || grep -qE "SCRIPT ERROR|Parse Error|Cannot export|ERROR: .*export" "$log"; then grep -vE "^\s*$|^\[ *[0-9]+%" "$log" | tail -40; exit 1; fi; }
( run --path "$L" --import; run --path "$L" --export-release launcher "$OUT/LastTide.exe" ) & LP=$!
run --path "$HERE" --import
( run --path "$HERE" --export-pack game "$OUT/game.pck" ); ( run --path "$HERE" --export-pack art "$OUT/art.pck" )
wait $LP; rm -rf "$L"
OUT="$OUT" BUILD="$BUILD" node -e '
const fs=require("fs"),c=require("crypto"),o=process.env.OUT,f=n=>{const b=fs.readFileSync(o+"/"+n);return{name:n,size:b.length,sha256:c.createHash("sha256").update(b).digest("hex")}};
const launcher=+/LAUNCHER := (\d+)/.exec(fs.readFileSync("launcher/boot.gd","utf8"))[1];
fs.writeFileSync(o+"/manifest.json",JSON.stringify({build:process.env.BUILD,launcher,exe:f("LastTide.exe"),files:[f("art.pck"),f("game.pck")]},null,1));'
ls -la "$OUT"
