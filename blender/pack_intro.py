"""Découpe les rendus de la scène d'introduction et écrit les WebP + les repères pour l'animation JS.
Usage : python pack_intro.py <dossier_rendu> <dossier_assets> <index.html>"""
import sys, json, re
from PIL import Image
src, dst, html = sys.argv[1], sys.argv[2], sys.argv[3]
m = json.load(open(src + '/meta.json'))
import os
if os.path.exists(src + '/street.png'):        # rendu what=truck : la rue déjà dans le jeu est gardée
    st = Image.open(src + '/street.png').convert('RGB')
    st.save(dst + '/intro_street.webp', 'WEBP', quality=76, method=6)
body = Image.open(src + '/body.png'); bx = body.getbbox()
bx = (bx[0] - 4, bx[1] - 4, bx[2] + 4, bx[3] + 4)
body.crop(bx).save(dst + '/intro_truck.webp', 'WEBP', quality=84, method=6, exact=True)
wh = Image.open(src + '/wheel.png'); cx, cy = m['wheels'][0]; R = int(m['r_px'] * 1.12)
wb = (int(cx) - R, int(cy) - R, int(cx) + R, int(cy) + R)
wh.crop(wb).save(dst + '/intro_wheel.webp', 'WEBP', quality=88, method=6, exact=True)
r = lambda v: round(v, 1)
meta = {'W': m['W'], 'H': m['H'], 'bx': bx[0], 'by': bx[1], 'wx': [r(w[0]) for w in m['wheels']], 'wy': r(m['wheels'][0][1]),
        'wr': R, 'pm': r(m['px_m']), 'gl': [r(m['ground'][0][0]), r(m['ground'][1][0]), r(m['ground'][0][1])],
        'gy': [r(m['gyro'][0][0]), r(m['gyro'][0][1])], 'hd': [r(v) for v in m['head']], 'tl': [r(v) for v in m['tail']], 'pv': [r(v) for v in m['pivot']]}
s = open(html, encoding='utf-8').read()
s, n = re.subn(r'const IM=.*?;// repères intro', 'const IM=' + json.dumps(meta, separators=(',', ':')) + ';// repères intro', s)
assert n == 1
open(html, 'w', encoding='utf-8').write(s)
print(meta)
