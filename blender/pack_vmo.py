"""Ajoute au jeu les minibus B1 et B2 vus de l'arrière (rendus par vmo_render.py).
Usage : python3 pack_vmo.py DOSSIER_RENDU DOSSIER_ASSETS"""
import sys, os, json
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
sj = json.load(open(os.path.join(dst, 'sprites.json'))); meta = json.load(open(os.path.join(src, 'van.json')))
items = []
for lab in ('B1', 'B2'):
    im = Image.open(os.path.join(src, 'van_%s.png' % lab)).convert('RGBA')
    a = im.getchannel('A').point(lambda v: 0 if v <= 12 else v if v >= 28 else round(v * (v - 12) / 16)); im.putalpha(a)
    b = a.getbbox(); im = im.crop(b); m = meta[lab]
    body = Image.open(os.path.join(src, 'van_%s.png' % lab)).getchannel('A').point(lambda v: 255 if v > 200 else 0).getbbox()
    items.append(('van_' + lab, im, {'ax': round(m['ax'] - b[0], 1), 'ay': round(m['ay'] - b[1], 1), 's': round(m['s'], 3),
                                     'bot': round(body[3] - m['ay'], 1)}))     # bas du véhicule (hors ombre) sous le point d'appui
W = sum(im.width for _, im, _ in items) + 2 * len(items); H = max(im.height for _, im, _ in items)
idx = sj['van_B1']['i'] if 'van_B1' in sj else len(sj['_sheets']); fn = 'sprites%d.webp' % idx
sheet = Image.new('RGBA', (W, H)); x = 0
for name, im, extra in items:
    sheet.paste(im, (x, 0)); sj[name] = dict({'i': idx, 'x': x, 'y': 0, 'w': im.width, 'h': im.height}, **extra); x += im.width + 2
sheet.save(os.path.join(dst, fn), quality=86, method=6)
if fn not in sj['_sheets']: sj['_sheets'].append(fn)
json.dump(sj, open(os.path.join(dst, 'sprites.json'), 'w'), separators=(',', ':'))
print(fn, sheet.size, {n: e for n, _, e in items})
