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
# véhicules de maintien de l'ordre (Iveco Daily, d'après photos ; décors dessinés par vmo_decals.py) :
# minibus vus de l'arrière (niveaux 1 à 6), camions du niveau 7, véhicule de l'intro
# $PY "$HERE/vmo_render.py" -- out="$OUT/vmo" samples=48 && python3 "$HERE/pack_vmo.py" "$OUT/vmo" "$HERE/../src/assets"
# $PY "$HERE/level6.py" -- out="$OUT/l6" samples=40 what=trucks && python3 "$HERE/pack_level6.py" "$OUT/l6" "$HERE/../src/assets"
# $PY "$HERE/intro_trucks.py" -- out="$OUT/intro" samples=48 what=truck && python3 "$HERE/pack_intro.py" "$OUT/intro" "$HERE/../src/assets" "$HERE/../src/index.html"
# images retenues dans le jeu : illustrations détourées (art/vehicules/), recalées sur les repères des véhicules 3D
# python3 "$HERE/pack_illustrations.py"
