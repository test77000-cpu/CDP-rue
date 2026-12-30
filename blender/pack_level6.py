"""Niveau 6 : ajoute au jeu la rue sans camions garés (pièce posée sur le décor) et les deux camions tournés vers le bas.
Usage : python pack_level6.py DOSSIER_RENDU DOSSIER_ASSETS   (après level6.py)"""
import sys, os, json
import numpy as np
from PIL import Image, ImageFilter
src, dst = sys.argv[1], sys.argv[2]
sj = json.load(open(os.path.join(dst, 'sprites.json')))
meta = json.load(open(os.path.join(src, 'truck6.json')))
# 1) pièce de décor : seulement là où les camions garés (et leur ombre) étaient, avec un bord fondu
#    (sans nouveau rendu du décor, what=trucks : la pièce déjà dans le jeu est reprise telle quelle)
if not os.path.exists(os.path.join(src, 'bg_notr.png')):
    e = sj['bg6']; sh = Image.open(os.path.join(dst, sj['_sheets'][e['i']])).convert('RGBA')
    items = [('bg6', sh.crop((e['x'], e['y'], e['x'] + e['w'], e['y'] + e['h'])), {'ox': e['ox'], 'oy': e['oy']})]
else:
    band = Image.open(os.path.join(src, 'bg_notr.png')).convert('RGB')
    H = band.height; oy = 1200 - H
    old = Image.open(os.path.join(dst, 'bg.webp')).convert('RGB').crop((0, oy, 2560, 1200))
    d = np.abs(np.asarray(band, np.int16) - np.asarray(old, np.int16)).sum(2)
    # ouverture (retire les petits écarts dus à la compression de l'ancien décor), puis bord élargi et fondu
    m = Image.fromarray(((d > 40) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    m = m.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(5))
    bb = m.point(lambda a: 255 if a > 2 else 0).getbbox()
    patch = band.convert('RGBA'); patch.putalpha(m); patch = patch.crop(bb)
    items = [('bg6', patch, {'ox': bb[0], 'oy': oy + bb[1]})]
# 2) camions : découpés au ras de leur ombre
for g, lab in enumerate(('B1', 'B2')):
    im = Image.open(os.path.join(src, 'truck6_%s.png' % lab)).convert('RGBA')
    # le sol attrape-ombre laisse un voile très léger partout : effacé en fondu sous 28/255
    a = im.getchannel('A').point(lambda v: 0 if v <= 12 else v if v >= 28 else round(v * (v - 12) / 16)); im.putalpha(a)
    b = a.getbbox(); im = im.crop(b); mt = meta[lab]
    items.append(('truck6_%d' % g, im, {'ax': round(mt['ax'] - b[0], 1), 'ay': round(mt['ay'] - b[1], 1), 's': round(mt['s'], 3)}))
W = sum(im.width for _, im, _ in items) + 2 * len(items); Hs = max(im.height for _, im, _ in items)
assert W <= 4096, W
# feuille déjà créée par un passage précédent : remplacée au même rang
new = 'bg6' not in sj; idx = len(sj['_sheets']) if new else sj['bg6']['i']; fn = 'sprites%d.webp' % idx
sheet = Image.new('RGBA', (W, Hs)); x = 0
for name, im, extra in items:
    sheet.paste(im, (x, 0)); sj[name] = dict({'i': idx, 'x': x, 'y': 0, 'w': im.width, 'h': im.height}, **extra); x += im.width + 2
sheet.save(os.path.join(dst, fn), quality=85, method=6)
if new: sj['_sheets'].append(fn)
json.dump(sj, open(os.path.join(dst, 'sprites.json'), 'w'), separators=(',', ':'))
print(fn, sheet.size, [(n, im.size) for n, im, _ in items])
