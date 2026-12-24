#!/bin/bash
# Rendu complet : fond + camions, puis sprites, puis atlas.
set -e
PY=${PY:-python}
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${OUT:-$HERE/../render}
mkdir -p "$OUT"
$PY "$HERE/render_bg.py" -- pct=100 samples=${BG_SAMPLES:-64} out="$OUT"
$PY "$HERE/sprites.py" -- out="$OUT" samples=${SP_SAMPLES:-16}
$PY "$HERE/pack.py" "$OUT" "$HERE/../assets"
echo DONE
# niveau 6 : rue sans camions garés + camions tournés vers le bas ; puis allègement des feuilles de sprites
# $PY "$HERE/level6.py" -- out="$OUT/l6" samples=64 && python3 "$HERE/pack_level6.py" "$OUT/l6" "$HERE/../src/assets"
# python3 "$HERE/compress_sheets.py" "$HERE/../src/assets"
