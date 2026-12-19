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
