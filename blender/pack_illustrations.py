"""Véhicules de maintien de l'ordre dessinés (illustrations fournies, détourées dans art/vehicules/) :
- niveaux 1 à 6 : B1 et B2 vus de l'arrière (ar_B1, ar_B2) ;
- niveau 7 : B1 et B2 vus de l'avant (av_B1, av_B2) ;
- intro : vue de profil (side) et roue animée découpée dans la même image.
Chaque dessin (redessiné d'après art/vehicules/references/, dans l'angle exact de la caméra) est recalé sur l'emprise du véhicule 3D qu'il remplace
(mêmes repères dans le jeu), réduit à sa taille d'affichage maximale, avec une ombre douce au sol.
Usage : python3 pack_illustrations.py   (depuis n'importe où ; écrit dans src/assets et src/index.html)"""
import os, json, re
from PIL import Image, ImageFilter, ImageDraw

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ART, AS = os.path.join(R, 'art', 'vehicules'), os.path.join(R, 'src', 'assets')
sj = json.load(open(os.path.join(AS, 'sprites.json')))

# emprise du corps (sans ombre) des véhicules 3D remplacés, en pixels de sprite : (x0, y0, x1, y1), point d'appui, échelle
REF = {'van_B1': ((171, 170, 516, 637), (315.2, 640.5), 89.424),
       'van_B2': ((182, 8, 527, 469), (381.5, 472.5), 89.424),
       'truck6_0': ((142, 1, 414, 459), (306.7, 295.3), 72.887),
       'truck6_1': ((205, 1, 477, 460), (312.3, 295.3), 72.887)}
# dessin source et rotation (degrés, sens inverse des aiguilles d'une montre)
SRC = {'van_B1': ('ar_B1', 0), 'van_B2': ('ar_B2', 0), 'truck6_0': ('av_B1', 0), 'truck6_1': ('av_B2', 0)}   # dessinés dans l'angle de la caméra : pas de rotation

def shadow(im, dx, dy, blur, op):
    a = im.getchannel('A').filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * op))
    sh = Image.new('RGBA', im.size, (6, 8, 14, 0)); sh.putalpha(a)
    out = Image.new('RGBA', im.size); out.alpha_composite(sh, (dx, dy)); out.alpha_composite(im)
    return out

def fit(name):
    (b0, b1, b2, b3), (ax, ay), s = REF[name]; src, rot = SRC[name]
    im = Image.open(os.path.join(ART, src + '.webp')).convert('RGBA').rotate(rot, resample=Image.BICUBIC, expand=True)
    im = im.crop(im.getchannel('A').getbbox())
    f = (b3 - b1) / im.height                         # même longueur à l'écran que le véhicule 3D
    im = im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS)
    pad = 24; big = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad)); big.alpha_composite(im, (pad, pad))
    big = shadow(big, 10, -12, 9, 0.42)                         # soleil derrière la caméra : ombre vers le fond
    # point d'appui : même position relative à l'emprise du corps (centre bas) que sur le véhicule 3D
    ocx, ow, oh = (b0 + b2) / 2, b2 - b0, b3 - b1
    nax = pad + im.width / 2 + (ax - ocx) * im.width / ow
    nay = pad + im.height + (ay - b3) * im.height / oh
    bot = (b3 - ay) * im.height / oh                            # bas du véhicule sous le point d'appui (placement des minibus)
    return big, {'ax': round(nax, 1), 'ay': round(nay, 1), 's': s, 'bot': round(bot, 1) if name.startswith('van') else None}

def pack(names, idx):
    items = []
    for n in names:
        im, e = fit(n); e = {k: v for k, v in e.items() if v is not None}; items.append((n, im, e))
    keep = [(k, e) for k, e in sj.items() if k != '_sheets' and isinstance(e, dict) and e.get('i') == idx and k not in names]
    sheet_old = Image.open(os.path.join(AS, sj['_sheets'][idx])).convert('RGBA')
    for k, e in keep:                                           # autres images de la même feuille (pièce de décor bg6)
        items.insert(0, (k, sheet_old.crop((e['x'], e['y'], e['x'] + e['w'], e['y'] + e['h'])), {kk: v for kk, v in e.items() if kk not in ('i', 'x', 'y', 'w', 'h')}))
    W = sum(im.width for _, im, _ in items) + 2 * len(items); H = max(im.height for _, im, _ in items)
    sheet = Image.new('RGBA', (W, H)); x = 0
    for n, im, e in items:
        sheet.paste(im, (x, 0)); sj[n] = dict({'i': idx, 'x': x, 'y': 0, 'w': im.width, 'h': im.height}, **e); x += im.width + 2
    sheet.save(os.path.join(AS, sj['_sheets'][idx]), quality=82, method=6)
    print(sj['_sheets'][idx], sheet.size, [(n, im.size) for n, im, _ in items])

pack(['van_B1', 'van_B2'], sj['van_B1']['i'])
pack(['truck6_0', 'truck6_1'], sj['truck6_0']['i'])
json.dump(sj, open(os.path.join(AS, 'sprites.json'), 'w'), separators=(',', ':'))

# ---------- intro : profil et roue ----------
H_ = os.path.join(R, 'src', 'index.html'); html = open(H_, encoding='utf-8').read()
IM = json.loads(re.search(r'const IM=(.*?);// repères intro', html).group(1))
side = Image.open(os.path.join(ART, 'side.webp')).convert('RGBA')
# repères mesurés sur le dessin (pixels de side.webp, 1000 x 562)
WH = [(209.5, 445.5), (739.0, 445.5)]; WR = 52.5                 # centres des roues, rayon du pneu
GYRO, HEAD, TAIL, FRONT, REAR = (420, 80), (95, 340), (933, 325), (38, 0), (968, 0)
f = (IM['wx'][1] - IM['wx'][0]) / (WH[1][0] - WH[0][0])         # même empattement à l'écran que l'ancien véhicule
body = side.resize((round(side.width * f), round(side.height * f)), Image.LANCZOS)
bb = body.getchannel('A').getbbox(); body = body.crop(bb)
P = lambda p: (round(IM['wx'][0] + (p[0] - WH[0][0]) * f, 1), round(IM['wy'] + (p[1] - WH[0][1]) * f, 1))
bx, by = P((bb[0] / f, bb[1] / f))
body.save(os.path.join(AS, 'intro_truck.webp'), quality=84, method=6)
# roue avant découpée en disque (posée sur la roue peinte, elle tourne pendant que le véhicule roule)
r = WR * 1.04; c = WH[0]
wheel = side.crop((round(c[0] - r), round(c[1] - r), round(c[0] + r), round(c[1] + r)))
m = Image.new('L', wheel.size, 0); ImageDraw.Draw(m).ellipse((1, 1, wheel.width - 2, wheel.height - 2), 255)
m = m.filter(ImageFilter.GaussianBlur(1)); wheel.putalpha(m)
wr = round(r * f); wheel = wheel.resize((2 * wr, 2 * wr), Image.LANCZOS)
wheel.save(os.path.join(AS, 'intro_wheel.webp'), quality=88, method=6)
IM.update({'bx': bx, 'by': by, 'wr': wr, 'gy': list(P(GYRO)), 'hd': list(P(HEAD)), 'tl': list(P(TAIL)),
           'gl': [P(FRONT)[0], P(REAR)[0], round(IM['wy'] + WR * f, 1)]})
html = re.sub(r'const IM=.*?;// repères intro', 'const IM=' + json.dumps(IM, separators=(',', ':')) + ';// repères intro', html)
open(H_, 'w', encoding='utf-8').write(html)
print('intro', IM)
