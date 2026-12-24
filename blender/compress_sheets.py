"""Allège les feuilles de sprites : la transparence (surtout les ombres douces, bruitées par le rendu) est lissée
et arrondie avant d'être compressée sans perte ; les couleurs sont en WebP qualité 85.
Usage : python compress_sheets.py DOSSIER_ASSETS [feuilles...]   (par défaut : toutes celles de sprites.json)"""
import sys, os, json
import numpy as np
from PIL import Image, ImageFilter
dst = sys.argv[1]
names = sys.argv[2:] or json.load(open(os.path.join(dst, 'sprites.json')))['_sheets']
for fn in names:
    p = os.path.join(dst, fn); before = os.path.getsize(p)
    im = Image.open(p).convert('RGBA'); A = im.getchannel('A')
    a = np.asarray(A, np.int32); med = np.asarray(A.filter(ImageFilter.MedianFilter(3)), np.int32)
    # contours nets (alpha élevé) gardés tels quels ; ombres : bruit retiré, 43 niveaux au lieu de 256
    b = np.where(a >= 235, a, np.where(med < 8, 0, (med // 6) * 6 + 3))
    b = np.where(a == 0, 0, b).clip(0, 255).astype(np.uint8)
    im.putalpha(Image.fromarray(b))
    im.save(p, 'WEBP', quality=85, alpha_quality=100, method=6)
    print(fn, before // 1024, '->', os.path.getsize(p) // 1024, 'Ko')
