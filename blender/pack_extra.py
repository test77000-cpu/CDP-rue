"""Ajoute des sprites rendus à part dans une feuille supplémentaire, sans refaire l'atlas existant.
Usage : python pack_extra.py DOSSIER_RENDU DOSSIER_ASSETS nom1 nom2 ...  (même traitement que pack.py)."""
import sys, os, json
from PIL import Image, ImageFilter, ImageChops
src, dst, names = sys.argv[1], sys.argv[2], sys.argv[3:]
meta = json.load(open(os.path.join(src, 'meta.json')))
sj = json.load(open(os.path.join(dst, 'sprites.json')))
SC = 0.8
items = []
for name in names:
    m = meta[name]
    im = Image.open(os.path.join(src, m['file'])).convert('RGBA')
    bb = im.getchannel('A').point(lambda a: 255 if a > 10 else 0).getbbox()
    im = im.crop(bb)
    im = im.resize((max(1, round(im.width * SC)), max(1, round(im.height * SC))), Image.LANCZOS)
    body = im.getchannel('A').point(lambda a: 255 if a > 200 else 0)
    ring = ImageChops.subtract(body.filter(ImageFilter.MaxFilter(3)), body).point(lambda a: 150 if a else 0)
    edge = Image.new('RGBA', im.size, (236, 242, 255, 0)); edge.putalpha(ring)
    items.append((name, Image.alpha_composite(im, edge), m, bb))
fn = sys.argv[0] and 'sprites%d.webp' % len(sj['_sheets'])
idx = len(sj['_sheets'])
S = 4096; x = y = rowh = 0; pos = {}
for name, im, m, bb in sorted(items, key=lambda t: -t[1].height):
    if x + im.width > S: x = 0; y += rowh + 2; rowh = 0
    pos[name] = (x, y); x += im.width + 2; rowh = max(rowh, im.height)
W = max(pos[n][0] + im.width for n, im, _, _ in items); H = max(pos[n][1] + im.height for n, im, _, _ in items)
sheet = Image.new('RGBA', (W, H))
for name, im, m, bb in items:
    px, py = pos[name]; sheet.paste(im, (px, py))
    sj[name] = {'i': idx, 'x': px, 'y': py, 'w': im.width, 'h': im.height, 'ax': round((m['ax'] - bb[0]) * SC, 1),
                'ay': round((m['ay'] - bb[1]) * SC, 1), 's': round(m['sref'] * SC, 3)}
sheet.save(os.path.join(dst, fn), quality=88, method=6); sj['_sheets'].append(fn)
json.dump(sj, open(os.path.join(dst, 'sprites.json'), 'w'), separators=(',', ':'))
print('feuille', fn, sheet.size, len(items), 'sprites')
