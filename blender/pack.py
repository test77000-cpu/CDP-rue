"""Assemble les sprites en un atlas WebP + JSON, convertit le fond et le calque des camions."""
import sys, os, json
from PIL import Image, ImageFilter, ImageChops
src, dst = sys.argv[1], sys.argv[2]
meta = json.load(open(os.path.join(src, 'meta.json')))
SC = 0.8          # légère réduction : suffit à l'écran, allège le téléchargement
items = []
for name, m in meta.items():
    im = Image.open(os.path.join(src, m['file'])).convert('RGBA')
    bb = im.getchannel('A').point(lambda a: 255 if a > 10 else 0).getbbox()
    im = im.crop(bb)
    im = im.resize((max(1, round(im.width * SC)), max(1, round(im.height * SC))), Image.LANCZOS)
    # fin liseré clair autour du personnage (pas autour de son ombre) pour le détacher du sol
    body = im.getchannel('A').point(lambda a: 255 if a > 200 else 0)
    ring = ImageChops.subtract(body.filter(ImageFilter.MaxFilter(3)), body).point(lambda a: 150 if a else 0)
    edge = Image.new('RGBA', im.size, (236, 242, 255, 0)); edge.putalpha(ring)
    im = Image.alpha_composite(im, edge)
    items.append((name, im, m, bb))
items.sort(key=lambda t: -t[1].height)
# plusieurs feuilles de 4096 px au plus (limite des navigateurs mobiles)
S = 4096; sheets = [[]]; x = y = rowh = 0; pos = {}
for name, im, m, bb in items:
    if x + im.width > S: x = 0; y += rowh + 2; rowh = 0
    if y + im.height > S: sheets.append([]); x = y = rowh = 0
    pos[name] = (len(sheets) - 1, x, y); sheets[-1].append(name); x += im.width + 2; rowh = max(rowh, im.height)
out = {'_sheets': []}
imgs = [Image.new('RGBA', (S, S)) for _ in sheets]
for name, im, m, bb in items:
    i, px, py = pos[name]; imgs[i].paste(im, (px, py))
    e = {'i': i, 'x': px, 'y': py, 'w': im.width, 'h': im.height, 'ax': round((m['ax'] - bb[0]) * SC, 1), 'ay': round((m['ay'] - bb[1]) * SC, 1), 's': round(m['sref'] * SC, 3)}
    if 'board' in m: e['board'] = [[round((a - bb[0]) * SC, 1), round((b - bb[1]) * SC, 1)] for a, b in m['board']]
    out[name] = e
for i, im in enumerate(imgs):
    bbx = im.getbbox(); im = im.crop((0, 0, S, bbx[3]))
    fn = 'sprites%d.webp' % i; im.save(os.path.join(dst, fn), quality=88, method=6); out['_sheets'].append(fn)
    print('sheet', fn, im.size)
json.dump(out, open(os.path.join(dst, 'sprites.json'), 'w'), separators=(',', ':'))
bg = Image.open(os.path.join(src, 'bg.png')).convert('RGB')
bg.save(os.path.join(dst, 'bg.webp'), quality=86, method=6)
tr = Image.open(os.path.join(src, 'trucks.png')).convert('RGBA')
bb = tr.getchannel('A').getbbox(); tc = tr.crop(bb)
tc.save(os.path.join(dst, 'trucks.webp'), quality=90, method=6)
json.dump({'x': bb[0], 'y': bb[1]}, open(os.path.join(dst, 'trucks.json'), 'w'))
print('trucks', bb)
